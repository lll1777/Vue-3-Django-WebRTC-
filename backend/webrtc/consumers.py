import json
import asyncio
import logging
from typing import Dict, Set, Optional, Any
from datetime import datetime, timedelta
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from channels.exceptions import StopConsumer
from django.contrib.auth import get_user_model
from django.utils import timezone
from django.core.cache import cache
from .models import Room, Participant, Whiteboard, WhiteboardPage, RoomMessage, WhiteboardElement

User = get_user_model()
logger = logging.getLogger(__name__)


class ConnectionMonitor:
    _instance: Optional['ConnectionMonitor'] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        self._initialized = True
        self.active_connections: Dict[str, Dict[str, Any]] = {}
        self.max_connections_per_room = 100
        self.max_total_connections = 1000
        self.heartbeat_timeout = 60
        self.cleanup_interval = 30
        
    def register_connection(self, room_id: str, user_id: int, channel_name: str) -> bool:
        cache_key = f"room_connections:{room_id}"
        room_connections = cache.get(cache_key, set())
        
        if len(room_connections) >= self.max_connections_per_room:
            logger.warning(f"Room {room_id} reached max connections")
            return False
        
        total_connections = cache.get("total_connections", 0)
        if total_connections >= self.max_total_connections:
            logger.warning("Server reached max total connections")
            return False
        
        room_connections.add(channel_name)
        cache.set(cache_key, room_connections, timeout=3600)
        cache.incr("total_connections", 1)
        
        self.active_connections[channel_name] = {
            'room_id': room_id,
            'user_id': user_id,
            'channel_name': channel_name,
            'last_heartbeat': timezone.now(),
            'connected_at': timezone.now()
        }
        
        logger.info(f"Connection registered: room={room_id}, user={user_id}, channel={channel_name}")
        return True
    
    def unregister_connection(self, channel_name: str):
        if channel_name not in self.active_connections:
            return
        
        conn_info = self.active_connections.pop(channel_name)
        room_id = conn_info['room_id']
        user_id = conn_info['user_id']
        
        cache_key = f"room_connections:{room_id}"
        room_connections = cache.get(cache_key, set())
        if channel_name in room_connections:
            room_connections.remove(channel_name)
            cache.set(cache_key, room_connections, timeout=3600)
        
        cache.decr("total_connections", 1)
        
        logger.info(f"Connection unregistered: room={room_id}, user={user_id}, channel={channel_name}")
    
    def update_heartbeat(self, channel_name: str):
        if channel_name in self.active_connections:
            self.active_connections[channel_name]['last_heartbeat'] = timezone.now()
    
    def get_room_connection_count(self, room_id: str) -> int:
        cache_key = f"room_connections:{room_id}"
        return len(cache.get(cache_key, set()))
    
    def is_connection_active(self, channel_name: str) -> bool:
        if channel_name not in self.active_connections:
            return False
        
        last_heartbeat = self.active_connections[channel_name]['last_heartbeat']
        timeout = timedelta(seconds=self.heartbeat_timeout)
        return (timezone.now() - last_heartbeat) < timeout
    
    async def cleanup_zombie_connections(self):
        now = timezone.now()
        timeout = timedelta(seconds=self.heartbeat_timeout)
        zombie_channels = []
        
        for channel_name, conn_info in list(self.active_connections.items()):
            if (now - conn_info['last_heartbeat']) > timeout:
                zombie_channels.append(channel_name)
        
        for channel_name in zombie_channels:
            logger.warning(f"Found zombie connection: {channel_name}")
            self.unregister_connection(channel_name)


connection_monitor = ConnectionMonitor()


class WhiteboardSyncManager:
    def __init__(self):
        self.sequence_numbers: Dict[str, int] = {}
        self.operation_cache: Dict[str, Dict[int, Any]] = {}
        self.committed_operations: Dict[str, Set[int]] = {}
        self.max_cache_size = 1000
        self.sync_window = 100
    
    def get_next_sequence(self, room_id: str) -> int:
        if room_id not in self.sequence_numbers:
            self.sequence_numbers[room_id] = 0
        self.sequence_numbers[room_id] += 1
        return self.sequence_numbers[room_id]
    
    def validate_sequence(self, room_id: str, sequence: int, operation_id: str) -> tuple[bool, str]:
        if room_id not in self.committed_operations:
            self.committed_operations[room_id] = set()
        
        if operation_id in self.committed_operations[room_id]:
            return False, 'DUPLICATE'
        
        expected = self.sequence_numbers.get(room_id, 0) + 1
        
        if sequence == expected:
            return True, 'OK'
        elif sequence < expected:
            if sequence in self.committed_operations.get(room_id, set()):
                return False, 'DUPLICATE'
            return True, 'OUT_OF_ORDER'
        else:
            return False, 'FUTURE'
    
    def cache_operation(self, room_id: str, sequence: int, operation: Any):
        if room_id not in self.operation_cache:
            self.operation_cache[room_id] = {}
        
        self.operation_cache[room_id][sequence] = operation
        
        if len(self.operation_cache[room_id]) > self.max_cache_size:
            sorted_seqs = sorted(self.operation_cache[room_id].keys())
            for seq in sorted_seqs[:-self.max_cache_size // 2]:
                del self.operation_cache[room_id][seq]
    
    def commit_operation(self, room_id: str, sequence: int, operation_id: str):
        if room_id not in self.committed_operations:
            self.committed_operations[room_id] = set()
        
        self.committed_operations[room_id].add(operation_id)
        
        if len(self.committed_operations[room_id]) > self.max_cache_size:
            self.committed_operations[room_id] = set(
                list(self.committed_operations[room_id])[-self.max_cache_size // 2:]
            )
    
    def get_missing_sequences(self, room_id: str, client_seq: int) -> list[int]:
        expected = self.sequence_numbers.get(room_id, 0)
        if client_seq >= expected:
            return []
        
        missing = []
        committed = self.committed_operations.get(room_id, set())
        
        for seq in range(client_seq + 1, expected + 1):
            if seq not in committed:
                missing.append(seq)
        
        return missing
    
    def get_cached_operations(self, room_id: str, sequences: list[int]) -> list[Any]:
        if room_id not in self.operation_cache:
            return []
        
        operations = []
        for seq in sorted(sequences):
            if seq in self.operation_cache[room_id]:
                operations.append(self.operation_cache[room_id][seq])
        
        return operations
    
    def reset_room(self, room_id: str):
        if room_id in self.sequence_numbers:
            del self.sequence_numbers[room_id]
        if room_id in self.operation_cache:
            del self.operation_cache[room_id]
        if room_id in self.committed_operations:
            del self.committed_operations[room_id]


whiteboard_sync_manager = WhiteboardSyncManager()


class RoomConsumer(AsyncWebsocketConsumer):
    HEARTBEAT_INTERVAL = 30
    
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.user = self.scope['user']
        self.channel_name = self.scope.get('channel_name', '')
        
        if not self.user.is_authenticated:
            logger.warning(f"Unauthenticated connection attempt: {self.channel_name}")
            await self.close(code=401)
            return
        
        self.room_group_name = f'room_{self.room_id}'
        self.is_connected = False
        self.participant = None
        self.room = None
        self.heartbeat_task = None
        self.cleanup_task = None
        
        try:
            if not connection_monitor.register_connection(
                self.room_id,
                self.user.id,
                self.channel_name
            ):
                await self.send(text_data=json.dumps({
                    'type': 'error',
                    'error_code': 'ROOM_FULL',
                    'message': '房间已满或服务器压力过大，请稍后重试',
                    'timestamp': timezone.now().isoformat()
                }))
                await self.close(code=1013)
                return
            
            self.room = await self.get_room()
            if not self.room:
                logger.warning(f"Room not found: {self.room_id}")
                connection_monitor.unregister_connection(self.channel_name)
                await self.close(code=404)
                return
            
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            
            await self.accept()
            
            self.participant = await self.add_participant()
            
            self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())
            
            self.is_connected = True
            
            await self.send_initial_state()
            
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'user_joined',
                    'user_id': self.user.id,
                    'user_name': f'{self.user.first_name} {self.user.last_name}',
                    'channel_name': self.channel_name,
                    'timestamp': timezone.now().isoformat()
                }
            )
            
            logger.info(f"User {self.user.id} connected to room {self.room_id}")
            
        except Exception as e:
            logger.error(f"Connection error: {str(e)}", exc_info=True)
            connection_monitor.unregister_connection(self.channel_name)
            try:
                await self.close(code=1011)
            except:
                pass
            raise StopConsumer()

    async def disconnect(self, close_code):
        logger.info(f"User {self.user.id} disconnecting from room {self.room_id}, code: {close_code}")
        
        self.is_connected = False
        
        if self.heartbeat_task:
            self.heartbeat_task.cancel()
            try:
                await self.heartbeat_task
            except asyncio.CancelledError:
                pass
        
        try:
            if self.participant:
                await self.update_participant_status('left')
                
                await self.channel_layer.group_send(
                    self.room_group_name,
                    {
                        'type': 'user_left',
                        'user_id': self.user.id,
                        'user_name': f'{self.user.first_name} {self.user.last_name}',
                        'channel_name': self.channel_name,
                        'timestamp': timezone.now().isoformat()
                    }
                )
            
            await self.channel_layer.group_discard(
                self.room_group_name,
                self.channel_name
            )
            
        except Exception as e:
            logger.error(f"Disconnect cleanup error: {str(e)}", exc_info=True)
        
        finally:
            connection_monitor.unregister_connection(self.channel_name)
            logger.info(f"User {self.user.id} fully disconnected from room {self.room_id}")

    async def _heartbeat_loop(self):
        while self.is_connected:
            try:
                connection_monitor.update_heartbeat(self.channel_name)
                
                await self.send(text_data=json.dumps({
                    'type': 'heartbeat',
                    'timestamp': timezone.now().isoformat()
                }))
                
                await asyncio.sleep(self.HEARTBEAT_INTERVAL)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Heartbeat error: {str(e)}")
                if not self.is_connected:
                    break
                await asyncio.sleep(5)

    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            connection_monitor.update_heartbeat(self.channel_name)
            
            if message_type == 'heartbeat':
                await self.send(text_data=json.dumps({
                    'type': 'heartbeat_ack',
                    'timestamp': timezone.now().isoformat()
                }))
                return
            
            if message_type == 'whiteboard_action':
                await self.handle_whiteboard_action(data)
                return
            
            if message_type == 'whiteboard_sync_request':
                await self.handle_whiteboard_sync_request(data)
                return
            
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
                'sync_state': self.handle_sync_state,
                'kick_user': self.handle_kick_user,
                'mute_all': self.handle_mute_all,
                'lock_room': self.handle_lock_room,
                'end_room': self.handle_end_room,
                'leave_room': self.handle_leave_room,
            }
            
            handler = handlers.get(message_type)
            if handler:
                await handler(data)
            else:
                logger.warning(f"Unknown message type: {message_type}")
                await self.send_error(f'Unknown message type: {message_type}')
                
        except json.JSONDecodeError:
            await self.send_error('Invalid JSON format')
        except Exception as e:
            logger.error(f"Message handling error: {str(e)}", exc_info=True)
            await self.send_error(f'Error: {str(e)}')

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
        
        self._update_room_participant_count()
        
        return participant

    @database_sync_to_async
    def update_participant_status(self, status):
        if self.participant:
            self.participant.refresh_from_db()
            self.participant.status = status
            if status == 'left':
                self.participant.leave_time = timezone.now()
                if self.participant.join_time:
                    duration = (self.participant.leave_time - self.participant.join_time).total_seconds()
                    self.participant.duration = int(duration)
            self.participant.save()
        
        self._update_room_participant_count()

    @database_sync_to_async
    def _update_room_participant_count(self):
        if self.room:
            count = Participant.objects.filter(
                room=self.room,
                status='joined'
            ).count()
            self.room.current_participants = count
            self.room.save()

    @database_sync_to_async
    def get_participants(self):
        if not self.room:
            return []
        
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
        
        whiteboard_seq = whiteboard_sync_manager.sequence_numbers.get(self.room_id, 0)
        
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
            'whiteboard_sequence': whiteboard_seq,
            'timestamp': timezone.now().isoformat()
        }))

    async def handle_offer(self, data):
        target_user_id = data.get('target_user_id')
        offer = data.get('offer')
        offer_id = data.get('offer_id', f"offer_{self.user.id}_{timezone.now().timestamp()}")
        
        if not target_user_id:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'broadcast_message',
                    'exclude_user_id': self.user.id,
                    'exclude_channel': self.channel_name,
                    'message': {
                        'type': 'offer',
                        'from_user_id': self.user.id,
                        'from_channel': self.channel_name,
                        'offer_id': offer_id,
                        'offer': offer,
                        'timestamp': timezone.now().isoformat()
                    }
                }
            )
        else:
            await self.channel_layer.group_send(
                self.room_group_name,
                {
                    'type': 'relay_message',
                    'from_user_id': self.user.id,
                    'target_user_id': target_user_id,
                    'message': {
                        'type': 'offer',
                        'from_user_id': self.user.id,
                        'from_channel': self.channel_name,
                        'offer_id': offer_id,
                        'offer': offer,
                        'timestamp': timezone.now().isoformat()
                    }
                }
            )

    async def handle_answer(self, data):
        target_user_id = data.get('target_user_id')
        answer = data.get('answer')
        offer_id = data.get('offer_id')
        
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
                        'offer_id': offer_id,
                        'answer': answer,
                        'timestamp': timezone.now().isoformat()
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
                        'candidate': candidate,
                        'timestamp': timezone.now().isoformat()
                    }
                }
            )

    @database_sync_to_async
    def update_media_state(self, audio_enabled=None, video_enabled=None, screen_sharing=None):
        if self.participant:
            self.participant.refresh_from_db()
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
                    'timestamp': timezone.now().isoformat()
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
                    'timestamp': timezone.now().isoformat()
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
                    'timestamp': timezone.now().isoformat()
                }
            }
        )

    @database_sync_to_async
    def update_hand_state(self, raised):
        if self.participant:
            self.participant.refresh_from_db()
            self.participant.hand_raised = raised
            if raised:
                self.participant.hand_raised_time = timezone.now()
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
                    'timestamp': timezone.now().isoformat()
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
                    'timestamp': timezone.now().isoformat()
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
        
        if not content or not content.strip():
            return
        
        message = await self.save_chat_message(content.strip(), message_type)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'message': {
                    'type': 'chat_message',
                    'id': str(message.id),
                    'sender_id': self.user.id,
                    'sender_name': f'{self.user.first_name} {self.user.last_name}',
                    'content': content.strip(),
                    'message_type': message_type,
                    'timestamp': message.created_at.isoformat()
                }
            }
        )

    async def handle_whiteboard_action(self, data):
        action = data.get('action')
        payload = data.get('payload', {})
        sequence = data.get('sequence')
        operation_id = data.get('operation_id')
        
        if not operation_id:
            operation_id = f"wb_{self.user.id}_{timezone.now().timestamp()}"
        
        is_valid, status = whiteboard_sync_manager.validate_sequence(
            self.room_id, sequence, operation_id
        )
        
        if status == 'DUPLICATE':
            logger.info(f"Duplicate whiteboard operation: {operation_id}")
            return
        
        if not is_valid and status == 'FUTURE':
            logger.warning(f"Future sequence received: {sequence}, expected: {whiteboard_sync_manager.sequence_numbers.get(self.room_id, 0) + 1}")
        
        if sequence is None or status != 'OK':
            sequence = whiteboard_sync_manager.get_next_sequence(self.room_id)
        else:
            whiteboard_sync_manager.sequence_numbers[self.room_id] = sequence
        
        operation_data = {
            'type': 'whiteboard_action',
            'action': action,
            'payload': payload,
            'user_id': self.user.id,
            'sequence': sequence,
            'operation_id': operation_id,
            'timestamp': timezone.now().isoformat()
        }
        
        whiteboard_sync_manager.cache_operation(self.room_id, sequence, operation_data)
        whiteboard_sync_manager.commit_operation(self.room_id, sequence, operation_id)
        
        await self._persist_whiteboard_action(action, payload, sequence, operation_id)
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_message',
                'exclude_user_id': self.user.id,
                'message': operation_data
            }
        )

    @database_sync_to_async
    def _persist_whiteboard_action(self, action, payload, sequence, operation_id):
        try:
            whiteboard, created = Whiteboard.objects.get_or_create(room=self.room)
            page, created = WhiteboardPage.objects.get_or_create(
                whiteboard=whiteboard,
                page_number=payload.get('page', 1)
            )
            
            element_type_map = {
                'pencil': 'pencil',
                'line': 'line',
                'rectangle': 'rectangle',
                'circle': 'circle',
                'text': 'text',
                'eraser': 'eraser',
                'highlight': 'highlighter'
            }
            
            element_type = element_type_map.get(action, 'pencil')
            
            WhiteboardElement.objects.create(
                page=page,
                element_type=element_type,
                element_id=operation_id,
                data=payload,
                color=payload.get('color', '#000000'),
                stroke_width=payload.get('strokeWidth', 2),
                opacity=payload.get('opacity', 1.0),
                x=payload.get('x', 0),
                y=payload.get('y', 0),
                width=payload.get('width', 0),
                height=payload.get('height', 0),
                created_by=self.user
            )
            
        except Exception as e:
            logger.error(f"Failed to persist whiteboard action: {str(e)}")

    async def handle_whiteboard_sync_request(self, data):
        client_sequence = data.get('client_sequence', 0)
        
        missing_sequences = whiteboard_sync_manager.get_missing_sequences(
            self.room_id, client_sequence
        )
        
        cached_operations = whiteboard_sync_manager.get_cached_operations(
            self.room_id, missing_sequences
        )
        
        current_sequence = whiteboard_sync_manager.sequence_numbers.get(self.room_id, 0)
        
        await self.send(text_data=json.dumps({
            'type': 'whiteboard_sync_response',
            'current_sequence': current_sequence,
            'client_sequence': client_sequence,
            'missing_count': len(missing_sequences),
            'operations': cached_operations,
            'timestamp': timezone.now().isoformat()
        }))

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
                        'timestamp': timezone.now().isoformat()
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
                        'timestamp': timezone.now().isoformat()
                    }
                }
            )

    async def handle_sync_state(self, data):
        participants = await self.get_participants()
        
        await self.send(text_data=json.dumps({
            'type': 'sync_state',
            'participants': participants,
            'whiteboard_sequence': whiteboard_sync_manager.sequence_numbers.get(self.room_id, 0),
            'timestamp': timezone.now().isoformat()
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
                    'kicked_by': self.user.id,
                    'timestamp': timezone.now().isoformat()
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
                    'muted_by': self.user.id,
                    'timestamp': timezone.now().isoformat()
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
                    'locked_by': self.user.id,
                    'timestamp': timezone.now().isoformat()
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
                    'ended_by': self.user.id,
                    'timestamp': timezone.now().isoformat()
                }
            }
        )
        
        whiteboard_sync_manager.reset_room(self.room_id)

    async def handle_leave_room(self, data):
        await self.disconnect(1000)

    async def relay_message(self, event):
        target_user_id = event.get('target_user_id')
        
        if str(target_user_id) == str(self.user.id):
            await self.send(text_data=json.dumps(event['message']))

    async def broadcast_message(self, event):
        exclude_user_id = event.get('exclude_user_id')
        exclude_channel = event.get('exclude_channel')
        
        should_send = True
        
        if exclude_user_id is not None and str(exclude_user_id) == str(self.user.id):
            should_send = False
        
        if exclude_channel and exclude_channel == self.channel_name:
            should_send = False
        
        if should_send:
            await self.send(text_data=json.dumps(event['message']))

    async def user_joined(self, event):
        await self.send(text_data=json.dumps(event))

    async def user_left(self, event):
        await self.send(text_data=json.dumps(event))

    async def send_error(self, message, error_code=None):
        error_data = {
            'type': 'error',
            'message': message,
            'timestamp': timezone.now().isoformat()
        }
        if error_code:
            error_data['error_code'] = error_code
        
        await self.send(text_data=json.dumps(error_data))
