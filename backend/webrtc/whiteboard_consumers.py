import json
import asyncio
import logging
from typing import Dict, List, Optional, Any
from channels.generic.websocket import AsyncWebsocketConsumer
from channels.db import database_sync_to_async
from django.utils import timezone
from django.core.cache import cache
from .whiteboard_sync import WhiteboardSyncManagerV2, WhiteboardOperation, VersionVector
from .models import Whiteboard, WhiteboardPage, WhiteboardElement

logger = logging.getLogger(__name__)


class WhiteboardConsumerMixin:
    async def handle_whiteboard_action_v2(self, data):
        operation_id = data.get('operation_id')
        action = data.get('action')
        payload = data.get('payload', {})
        client_sequence = data.get('sequence')
        client_version = data.get('version', {})
        
        if not operation_id:
            operation_id = f"wb_{self.user.id}_{timezone.now().timestamp()}"
        
        sync_manager = WhiteboardSyncManagerV2.get_room_manager(self.room_id)
        
        client_lamport = client_version.get('lamport_timestamp') if client_version else None
        
        validation = sync_manager.validate_operation_order(
            operation_id,
            self.user.id,
            client_sequence or 0
        )
        
        is_valid, status = validation
        
        if status == 'DUPLICATE':
            logger.info(f"Duplicate whiteboard operation: {operation_id}")
            return
        
        if not is_valid and status == 'FUTURE':
            logger.warning(f"Future operation received: {operation_id}, requesting sync")
            await self.send_whiteboard_sync_response(sync_manager)
            return
        
        operation, added = sync_manager.submit_operation(
            operation_id=operation_id,
            user_id=self.user.id,
            action=action,
            payload=payload,
            client_sequence=client_sequence,
            client_lamport=client_lamport
        )
        
        if added:
            await self._persist_whiteboard_operation(operation)
        
        broadcast_data = {
            'type': 'whiteboard_action',
            'operation_id': operation.operation_id,
            'user_id': operation.user_id,
            'action': operation.action,
            'payload': operation.payload,
            'version': operation.version.to_dict(),
            'parent_id': operation.parent_id,
            'timestamp': operation.created_at.isoformat(),
            'is_new': added
        }
        
        await self.channel_layer.group_send(
            self.room_group_name,
            {
                'type': 'broadcast_whiteboard',
                'exclude_user_id': self.user.id,
                'message': broadcast_data
            }
        )
        
        await self.send(text_data=json.dumps({
            'type': 'whiteboard_ack',
            'operation_id': operation.operation_id,
            'version': operation.version.to_dict(),
            'status': 'committed',
            'timestamp': timezone.now().isoformat()
        }))
    
    async def handle_whiteboard_sync_request_v2(self, data):
        client_state = data.get('client_state', {})
        since_lamport = client_state.get('max_lamport', 0)
        user_sequences = client_state.get('user_sequences', {})
        known_operations = data.get('known_operations', [])
        
        sync_manager = WhiteboardSyncManagerV2.get_room_manager(self.room_id)
        
        operations = sync_manager.get_operations_since(
            since_lamport=since_lamport if since_lamport > 0 else None,
            since_user_sequences=user_sequences if user_sequences else None
        )
        
        if known_operations:
            known_set = set(known_operations)
            operations = [op for op in operations if op.operation_id not in known_set]
        
        sync_state = sync_manager.get_sync_state()
        
        response = {
            'type': 'whiteboard_sync_response',
            'sync_state': sync_state,
            'operations': [op.to_dict() for op in operations],
            'operation_count': len(operations),
            'is_full_sync': since_lamport == 0,
            'timestamp': timezone.now().isoformat()
        }
        
        logger.info(f"Sync response: {len(operations)} operations for room {self.room_id}")
        
        await self.send(text_data=json.dumps(response))
    
    async def handle_whiteboard_checkpoint(self, data):
        sync_manager = WhiteboardSyncManagerV2.get_room_manager(self.room_id)
        checkpoint = sync_manager.create_checkpoint()
        
        await self.send(text_data=json.dumps({
            'type': 'whiteboard_checkpoint',
            'checkpoint': checkpoint,
            'timestamp': timezone.now().isoformat()
        }))
    
    async def broadcast_whiteboard(self, event):
        exclude_user_id = event.get('exclude_user_id')
        exclude_channel = event.get('exclude_channel')
        
        should_send = True
        
        if exclude_user_id is not None and str(exclude_user_id) == str(self.user.id):
            should_send = False
        
        if exclude_channel and exclude_channel == self.channel_name:
            should_send = False
        
        if should_send:
            await self.send(text_data=json.dumps(event['message']))
    
    async def send_whiteboard_sync_response(self, sync_manager):
        sync_state = sync_manager.get_sync_state()
        
        await self.send(text_data=json.dumps({
            'type': 'whiteboard_sync_required',
            'sync_state': sync_state,
            'message': 'Operation out of order, please sync',
            'timestamp': timezone.now().isoformat()
        }))
    
    @database_sync_to_async
    def _persist_whiteboard_operation(self, operation: WhiteboardOperation):
        try:
            whiteboard, created = Whiteboard.objects.get_or_create(room_id=self.room_id)
            
            page_number = operation.payload.get('page', 1)
            page, created = WhiteboardPage.objects.get_or_create(
                whiteboard=whiteboard,
                page_number=page_number
            )
            
            element_type_map = {
                'pencil': 'pencil',
                'line': 'line',
                'rectangle': 'rectangle',
                'circle': 'circle',
                'text': 'text',
                'eraser': 'eraser',
                'highlighter': 'highlighter',
                'arrow': 'arrow'
            }
            
            element_type = element_type_map.get(operation.action, 'pencil')
            
            WhiteboardElement.objects.create(
                page=page,
                element_type=element_type,
                element_id=operation.operation_id,
                data=operation.payload,
                color=operation.payload.get('color', '#000000'),
                stroke_width=operation.payload.get('strokeWidth', 2),
                opacity=operation.payload.get('opacity', 1.0),
                x=operation.payload.get('x', 0),
                y=operation.payload.get('y', 0),
                width=operation.payload.get('width', 0),
                height=operation.payload.get('height', 0),
                version_lamport=operation.version.lamport_timestamp,
                version_sequence=operation.version.sequence,
                created_by_id=operation.user_id
            )
            
            logger.debug(f"Persisted whiteboard operation {operation.operation_id}")
            
        except Exception as e:
            logger.error(f"Failed to persist whiteboard operation: {str(e)}", exc_info=True)
    
    async def get_whiteboard_state(self):
        sync_manager = WhiteboardSyncManagerV2.get_room_manager(self.room_id)
        return sync_manager.get_sync_state()


class WhiteboardSyncConsumer(AsyncWebsocketConsumer, WhiteboardConsumerMixin):
    async def connect(self):
        self.room_id = self.scope['url_route']['kwargs']['room_id']
        self.user = self.scope['user']
        self.channel_name = self.scope.get('channel_name', '')
        
        if not self.user.is_authenticated:
            await self.close(code=401)
            return
        
        self.room_group_name = f'wb_room_{self.room_id}'
        
        await self.channel_layer.group_add(
            self.room_group_name,
            self.channel_name
        )
        
        await self.accept()
        
        sync_manager = WhiteboardSyncManagerV2.get_room_manager(self.room_id)
        sync_state = sync_manager.get_sync_state()
        
        await self.send(text_data=json.dumps({
            'type': 'wb_connected',
            'room_id': self.room_id,
            'sync_state': sync_state,
            'timestamp': timezone.now().isoformat()
        }))
        
        logger.info(f"Whiteboard sync connected: user={self.user.id}, room={self.room_id}")
    
    async def disconnect(self, close_code):
        await self.channel_layer.group_discard(
            self.room_group_name,
            self.channel_name
        )
        logger.info(f"Whiteboard sync disconnected: user={self.user.id}, room={self.room_id}")
    
    async def receive(self, text_data):
        try:
            data = json.loads(text_data)
            message_type = data.get('type')
            
            if message_type == 'whiteboard_action':
                await self.handle_whiteboard_action_v2(data)
                
            elif message_type == 'whiteboard_sync_request':
                await self.handle_whiteboard_sync_request_v2(data)
                
            elif message_type == 'whiteboard_checkpoint':
                await self.handle_whiteboard_checkpoint(data)
                
            elif message_type == 'heartbeat':
                await self.send(text_data=json.dumps({
                    'type': 'heartbeat_ack',
                    'timestamp': timezone.now().isoformat()
                }))
                
            else:
                logger.warning(f"Unknown whiteboard message type: {message_type}")
                
        except json.JSONDecodeError:
            logger.error("Invalid JSON in whiteboard message")
        except Exception as e:
            logger.error(f"Whiteboard message handling error: {str(e)}", exc_info=True)
    
    async def broadcast_whiteboard(self, event):
        exclude_user_id = event.get('exclude_user_id')
        
        if exclude_user_id is None or str(exclude_user_id) != str(self.user.id):
            await self.send(text_data=json.dumps(event['message']))
