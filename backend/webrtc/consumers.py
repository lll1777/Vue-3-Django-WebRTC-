import json
import asyncio
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.contrib.auth import get_user_model
from .models import Room, Participant, Whiteboard, WhiteboardPage, RoomMessage
from datetime import datetime

User = get_user_model()


class RoomConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.user = self.scope['user']
        
        if not self.user.is_authenticated:
            await self.close(code=401)
            return
        
        self.room_group_name = f'room_{self.room_id}'
        
        self.room = await self.get_room()
        if not self.room:
            await self.close(code=404)
            return
        
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        self.participant = await self.add_participant()
        
        await self.send_initial_state()
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'user_joined',
                'user_id': self.user.id,
                'user_name': f'{self.user.first_name} {self.user.last_name}',
                'timestamp': datetime.now().isoformat()
            }
        )

    async def disconnect(self, close_code):
        if hasattr(self, 'participant'):
            await self.update_participant_status('left')
            
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_left',
                    'user_id': self.user.id,
                    'user_name': f'{self.user.first_name} {self.user.last_name}',
                    'timestamp': datetime.now().isoformat()
                }
            )
        
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            handlers = {
                'offer': self.handle_offer,
                'answer': self.handle_answer,
                'ice_candidate': self.handle_ice_candidate,
                'mute_audio': self.handle_mute_audio,
                'mute_video': self.handle_mute_video,
                'toggle_screen': self.handle_toggle_screen,
                'raise_hand': self.handle_raise_hand,
                'lower_hand': self.handle_lower_hand,
                'chat_message': self.handle_chat_message,
                'control_request': self.handle_control_request,
                'control_response': self.handle_control_response,
                'whiteboard_action': self.handle_whiteboard_action,
                'sync_state': self.handle_sync_state,
                'kick_user': self.handle_kick_user,
                'mute_all': self.handle_mute_all,
                'lock_room': self.handle_lock_room,
                'end_room': self.handle_end_room,
            }
            
            handler = handlers.get(message_type)
            if handler:
                await handler(data)
            else:
                await self.send_error(f'Unknown message type: {message_type}')
                
        except json.JSONDecodeError:
            await self.send_error('Invalid JSON format')
        except Exception as e:
            await self.send_error(str(e))

    @database_sync_to_async
    def get_room(self):
        try:
            return Room.objects.select_related('teacher').get(id=self.room_id)
        except Room.DoesNotExist:
            return None

    @database_sync_to_async
    def add_participant(self):
        participant, created = Participant.objects.get_or_create(
            room=self.room,
            user=self.user,
            defaults={
                'role': 'host' if self.user == self.room.teacher else 'participant',
                'status': 'joined'
            }
        )
        if not created:
            participant.status = 'joined'
            participant.save()
        
        self.room.current_participants = Participant.objects.filter(
            room=self.room,
            status='joined'
        ).count()
        self.room.save()
        
        return participant

    @database_sync_to_async
    def update_participant_status(self, status):
        if hasattr(self, 'participant'):
            self.participant.status = status
            self.participant.save()
        
        self.room.current_participants = Participant.objects.filter(
            room=self.room,
            status='joined'
        ).count()
        self.room.save()

    @database_sync_to_async
    def get_participants(self):
        participants = Participant.objects.filter(
            room=self.room,
            status='joined'
        ).select_related('user')
        
        return [{
            'id': p.user.id,
            'name': f'{p.user.first_name} {p.user.last_name}',
            'role': p.role,
            'audio_enabled': p.audio_enabled,
            'video_enabled': p.video_enabled,
            'screen_sharing': p.screen_sharing,
            'hand_raised': p.hand_raised,
            'is_muted': p.is_muted,
            'join_time': p.join_time.isoformat() if p.join_time else None
        } for p in participants]

    async def send_initial_state(self):
        participants = await self.get_participants()
        
        await self.send(text_data=json.dumps({
            'type': 'room_state',
            'room_id': str(self.room.id),
            'room_name': self.room.name,
            'status': self.room.status,
            'teacher': {
                'id': self.room.teacher.id,
                'name': f'{self.room.teacher.first_name} {self.room.teacher.last_name}'
            },
            'participants': participants,
            'config': self.room.get_config(),
            'timestamp': datetime.now().isoformat()
        }))

    async def handle_offer(self, data):
        target_user_id = data.get('target_user_id')
        offer = data.get('offer')
        
        if target_user_id:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'relay_message',
                    'from_user_id': self.user.id,
                    'target_user_id': target_user_id,
                    'message': {
                        'type': 'offer',
                        'from_user_id': self.user.id,
                        'offer': offer
                    }
                }
            )
        else:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'broadcast_message',
                    'exclude_user_id': self.user.id,
                    'message': {
                        'type': 'offer',
                        'from_user_id': self.user.id,
                        'offer': offer
                    }
                }
            )

    async def handle_answer(self, data):
        target_user_id = data.get('target_user_id')
        answer = data.get('answer')
        
        if target_user_id:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'relay_message',
                    'from_user_id': self.user.id,
                    'target_user_id': target_user_id,
                    'message': {
                        'type': 'answer',
                        'from_user_id': self.user.id,
                        'answer': answer
                    }
                }
            )

    async def handle_ice_candidate(self, data):
        target_user_id = data.get('target_user_id')
        candidate = data.get('candidate')
        
        if target_user_id:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'relay_message',
                    'from_user_id': self.user.id,
                    'target_user_id': target_user_id,
                    'message': {
                        'type': 'ice_candidate',
                        'from_user_id': self.user.id,
                        'candidate': candidate
                    }
                }
            )

    @database_sync_to_async
    def update_media_state(self, audio_enabled=None, video_enabled=None, screen_sharing=None):
        if hasattr(self, 'participant'):
            if audio_enabled is not None:
                self.participant.audio_enabled = audio_enabled
            if video_enabled is not None:
                self.participant.video_enabled = video_enabled
            if screen_sharing is not None:
                self.participant.screen_sharing = screen_sharing
            self.participant.save()

    async def handle_mute_audio(self, data):
        muted = data.get('muted', False)
        await self.update_media_state(audio_enabled=not muted)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'user_mute_audio',
                    'user_id': self.user.id,
                    'muted': muted,
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    async def handle_mute_video(self, data):
        muted = data.get('muted', False)
        await self.update_media_state(video_enabled=not muted)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'user_mute_video',
                    'user_id': self.user.id,
                    'muted': muted,
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    async def handle_toggle_screen(self, data):
        sharing = data.get('sharing', False)
        await self.update_media_state(screen_sharing=sharing)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'user_screen_share',
                    'user_id': self.user.id,
                    'sharing': sharing,
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    @database_sync_to_async
    def update_hand_state(self, raised):
        if hasattr(self, 'participant'):
            self.participant.hand_raised = raised
            if raised:
                self.participant.hand_raised_time = datetime.now()
            else:
                self.participant.hand_raised_time = None
            self.participant.save()

    async def handle_raise_hand(self, data):
        await self.update_hand_state(True)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'user_raise_hand',
                    'user_id': self.user.id,
                    'user_name': f'{self.user.first_name} {self.user.last_name}',
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    async def handle_lower_hand(self, data):
        await self.update_hand_state(False)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'user_lower_hand',
                    'user_id': self.user.id,
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    @database_sync_to_async
    def save_chat_message(self, content, message_type='chat'):
        return RoomMessage.objects.create(
            room=self.room,
            sender=self.user,
            content=content,
            message_type=message_type
        )

    async def handle_chat_message(self, data):
        content = data.get('content', '')
        message_type = data.get('message_type', 'chat')
        
        message = await self.save_chat_message(content, message_type)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'chat_message',
                    'id': str(message.id),
                    'sender_id': self.user.id,
                    'sender_name': f'{self.user.first_name} {self.user.last_name}',
                    'content': content,
                    'message_type': message_type,
                    'timestamp': message.created_at.isoformat()
                }
            }
        )

    async def handle_whiteboard_action(self, data):
        action = data.get('action')
        payload = data.get('payload', {})
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'exclude_user_id': self.user.id,
                'message': {
                    'type': 'whiteboard_action',
                    'action': action,
                    'payload': payload,
                    'user_id': self.user.id,
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    async def handle_control_request(self, data):
        target_user_id = data.get('target_user_id')
        action = data.get('action')
        
        if target_user_id:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'relay_message',
                    'from_user_id': self.user.id,
                    'target_user_id': target_user_id,
                    'message': {
                        'type': 'control_request',
                        'from_user_id': self.user.id,
                        'action': action,
                        'timestamp': datetime.now().isoformat()
                    }
                }
            )

    async def handle_control_response(self, data):
        target_user_id = data.get('target_user_id')
        action = data.get('action')
        accepted = data.get('accepted', False)
        
        if target_user_id:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'relay_message',
                    'from_user_id': self.user.id,
                    'target_user_id': target_user_id,
                    'message': {
                        'type': 'control_response',
                        'from_user_id': self.user.id,
                        'action': action,
                        'accepted': accepted,
                        'timestamp': datetime.now().isoformat()
                    }
                }
            )

    async def handle_sync_state(self, data):
        participants = await self.get_participants()
        
        await self.send(text_data=json.dumps({
            'type': 'sync_state',
            'participants': participants,
            'timestamp': datetime.now().isoformat()
        }))

    async def handle_kick_user(self, data):
        if self.user != self.room.teacher:
            await self.send_error('Only teacher can kick users')
            return
        
        target_user_id = data.get('user_id')
        reason = data.get('reason', '')
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'user_kicked',
                    'user_id': target_user_id,
                    'reason': reason,
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    async def handle_mute_all(self, data):
        if self.user != self.room.teacher:
            await self.send_error('Only teacher can mute all')
            return
        
        mute = data.get('mute', True)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'mute_all',
                    'mute': mute,
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    async def handle_lock_room(self, data):
        if self.user != self.room.teacher:
            await self.send_error('Only teacher can lock room')
            return
        
        locked = data.get('locked', True)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'room_locked',
                    'locked': locked,
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    async def handle_end_room(self, data):
        if self.user != self.room.teacher:
            await self.send_error('Only teacher can end room')
            return
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'room_ended',
                    'timestamp': datetime.now().isoformat()
                }
            }
        )

    async def relay_message(self, event):
        target_user_id = event.get('target_user_id')
        
        if str(target_user_id) == str(self.user.id):
            await self.send(text_data=json.dumps(event['message']))

    async def broadcast_message(self, event):
        exclude_user_id = event.get('exclude_user_id')
        
        if exclude_user_id is None or str(exclude_user_id) != str(self.user.id):
            await self.send(text_data=json.dumps(event['message']))

    async def user_joined(self, event):
        await self.send(text_data=json.dumps(event))

    async def user_left(self, event):
        await self.send(text_data=json.dumps(event))

    async def send_error(self, message):
        await self.send(text_data=json.dumps({
            'type': 'error',
            'message': message,
            'timestamp': datetime.now().isoformat()
        }))
