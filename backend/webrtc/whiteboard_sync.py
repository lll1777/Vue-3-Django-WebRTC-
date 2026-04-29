import json
import logging
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
from django.utils import timezone
from django.core.cache import cache
from channels.db import database_sync_to_async

logger = logging.getLogger(__name__)


@dataclass
class VersionVector:
    user_id: int
    sequence: int
    lamport_timestamp: int
    
    def to_dict(self) -> Dict:
        return {
            'user_id': self.user_id,
            'sequence': self.sequence,
            'lamport_timestamp': self.lamport_timestamp
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'VersionVector':
        return cls(
            user_id=data['user_id'],
            sequence=data['sequence'],
            lamport_timestamp=data['lamport_timestamp']
        )
    
    def compare(self, other: 'VersionVector') -> int:
        if self.lamport_timestamp < other.lamport_timestamp:
            return -1
        elif self.lamport_timestamp > other.lamport_timestamp:
            return 1
        else:
            if self.user_id < other.user_id:
                return -1
            elif self.user_id > other.user_id:
                return 1
            return 0
    
    def __lt__(self, other):
        return self.compare(other) < 0
    
    def __eq__(self, other):
        return self.compare(other) == 0
    
    def __gt__(self, other):
        return self.compare(other) > 0


@dataclass
class WhiteboardOperation:
    operation_id: str
    room_id: str
    user_id: int
    action: str
    payload: Dict
    version: VersionVector
    parent_id: Optional[str]
    created_at: datetime
    status: str = 'pending'
    
    def to_dict(self) -> Dict:
        return {
            'operation_id': self.operation_id,
            'room_id': self.room_id,
            'user_id': self.user_id,
            'action': self.action,
            'payload': self.payload,
            'version': self.version.to_dict(),
            'parent_id': self.parent_id,
            'created_at': self.created_at.isoformat(),
            'status': self.status
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'WhiteboardOperation':
        return cls(
            operation_id=data['operation_id'],
            room_id=data['room_id'],
            user_id=data['user_id'],
            action=data['action'],
            payload=data['payload'],
            version=VersionVector.from_dict(data['version']),
            parent_id=data.get('parent_id'),
            created_at=datetime.fromisoformat(data['created_at']) if isinstance(data['created_at'], str) else data['created_at'],
            status=data.get('status', 'pending')
        )


class OperationBuffer:
    def __init__(self, max_size: int = 1000):
        self.operations: Dict[str, WhiteboardOperation] = {}
        self.sorted_operations: List[WhiteboardOperation] = []
        self.max_size = max_size
        self._needs_sort = False
    
    def add(self, op: WhiteboardOperation) -> bool:
        if op.operation_id in self.operations:
            logger.debug(f"Operation already in buffer: {op.operation_id}")
            return False
        
        if len(self.operations) >= self.max_size:
            self._prune_oldest()
        
        self.operations[op.operation_id] = op
        self.sorted_operations.append(op)
        self._needs_sort = True
        
        return True
    
    def get(self, operation_id: str) -> Optional[WhiteboardOperation]:
        return self.operations.get(operation_id)
    
    def get_all_sorted(self) -> List[WhiteboardOperation]:
        if self._needs_sort:
            self.sorted_operations.sort(key=lambda x: x.version)
            self._needs_sort = False
        return self.sorted_operations
    
    def get_since(self, min_version: Optional[VersionVector] = None) -> List[WhiteboardOperation]:
        sorted_ops = self.get_all_sorted()
        
        if min_version is None:
            return sorted_ops
        
        result = []
        for op in sorted_ops:
            if op.version > min_version:
                result.append(op)
        
        return result
    
    def get_missing(self, known_ids: List[str]) -> List[WhiteboardOperation]:
        known_set = set(known_ids)
        result = []
        for op in self.get_all_sorted():
            if op.operation_id not in known_set:
                result.append(op)
        return result
    
    def contains(self, operation_id: str) -> bool:
        return operation_id in self.operations
    
    def _prune_oldest(self):
        sorted_ops = self.get_all_sorted()
        remove_count = max(1, len(sorted_ops) // 4)
        to_remove = sorted_ops[:remove_count]
        
        for op in to_remove:
            del self.operations[op.operation_id]
        
        self.sorted_operations = sorted_ops[remove_count:]
        logger.info(f"Pruned {remove_count} oldest operations from buffer")
    
    def clear(self):
        self.operations.clear()
        self.sorted_operations.clear()
        self._needs_sort = False
    
    def size(self) -> int:
        return len(self.operations)


class UserClock:
    def __init__(self, user_id: int):
        self.user_id = user_id
        self.sequence = 0
        self.lamport = 0
    
    def tick(self) -> Tuple[int, int]:
        self.sequence += 1
        self.lamport += 1
        return self.sequence, self.lamport
    
    def merge(self, other_lamport: int) -> int:
        self.lamport = max(self.lamport, other_lamport) + 1
        return self.lamport
    
    def get_version(self) -> VersionVector:
        return VersionVector(
            user_id=self.user_id,
            sequence=self.sequence,
            lamport_timestamp=self.lamport
        )


class WhiteboardSyncManagerV2:
    _instances: Dict[str, 'WhiteboardSyncManagerV2'] = {}
    
    MAX_BUFFER_SIZE = 2000
    CACHE_TIMEOUT = 86400
    
    def __new__(cls, room_id: str):
        if room_id not in cls._instances:
            cls._instances[room_id] = super().__new__(cls)
            cls._instances[room_id]._initialized = False
        return cls._instances[room_id]
    
    def __init__(self, room_id: str):
        if self._initialized:
            return
        
        self._initialized = True
        self.room_id = room_id
        self.operation_buffer = OperationBuffer(self.MAX_BUFFER_SIZE)
        self.user_clocks: Dict[int, UserClock] = {}
        self.committed_ids: set = set()
        
        self._load_from_cache()
    
    def _get_cache_key(self) -> str:
        return f"wb_sync:{self.room_id}"
    
    def _load_from_cache(self):
        cached = cache.get(self._get_cache_key())
        if cached:
            try:
                data = json.loads(cached)
                
                for op_data in data.get('operations', []):
                    op = WhiteboardOperation.from_dict(op_data)
                    self.operation_buffer.add(op)
                    if op.status == 'committed':
                        self.committed_ids.add(op.operation_id)
                
                for user_id, clock_data in data.get('user_clocks', {}).items():
                    clock = UserClock(int(user_id))
                    clock.sequence = clock_data.get('sequence', 0)
                    clock.lamport = clock_data.get('lamport', 0)
                    self.user_clocks[int(user_id)] = clock
                
                logger.info(f"Loaded {self.operation_buffer.size()} operations from cache for room {self.room_id}")
            except Exception as e:
                logger.error(f"Failed to load from cache: {e}")
    
    def _save_to_cache(self):
        try:
            data = {
                'operations': [op.to_dict() for op in self.operation_buffer.get_all_sorted()],
                'user_clocks': {
                    str(uid): {'sequence': c.sequence, 'lamport': c.lamport}
                    for uid, c in self.user_clocks.items()
                }
            }
            cache.set(self._get_cache_key(), json.dumps(data), self.CACHE_TIMEOUT)
        except Exception as e:
            logger.error(f"Failed to save to cache: {e}")
    
    def get_or_create_clock(self, user_id: int) -> UserClock:
        if user_id not in self.user_clocks:
            self.user_clocks[user_id] = UserClock(user_id)
        return self.user_clocks[user_id]
    
    def submit_operation(
        self,
        operation_id: str,
        user_id: int,
        action: str,
        payload: Dict,
        client_sequence: Optional[int] = None,
        client_lamport: Optional[int] = None,
        parent_id: Optional[str] = None
    ) -> Tuple[WhiteboardOperation, bool]:
        
        if operation_id in self.committed_ids:
            logger.debug(f"Operation already committed: {operation_id}")
            existing = self.operation_buffer.get(operation_id)
            return existing, False
        
        clock = self.get_or_create_clock(user_id)
        
        if client_lamport:
            clock.merge(client_lamport)
        
        sequence, lamport = clock.tick()
        
        version = VersionVector(
            user_id=user_id,
            sequence=sequence,
            lamport_timestamp=lamport
        )
        
        operation = WhiteboardOperation(
            operation_id=operation_id,
            room_id=self.room_id,
            user_id=user_id,
            action=action,
            payload=payload,
            version=version,
            parent_id=parent_id,
            created_at=timezone.now(),
            status='committed'
        )
        
        added = self.operation_buffer.add(operation)
        self.committed_ids.add(operation_id)
        
        self._save_to_cache()
        
        logger.debug(f"Submitted operation {operation_id} with version ({sequence}, {lamport})")
        
        return operation, added
    
    def get_operations_since(
        self,
        since_lamport: Optional[int] = None,
        since_user_sequences: Optional[Dict[int, int]] = None
    ) -> List[WhiteboardOperation]:
        
        all_ops = self.operation_buffer.get_all_sorted()
        
        if since_lamport is None and not since_user_sequences:
            return all_ops
        
        result = []
        for op in all_ops:
            include = True
            
            if since_lamport is not None and op.version.lamport_timestamp <= since_lamport:
                include = False
            
            if since_user_sequences and include:
                user_seq = since_user_sequences.get(op.user_id, 0)
                if op.version.sequence <= user_seq:
                    include = False
            
            if include:
                result.append(op)
        
        return result
    
    def get_sync_state(self) -> Dict:
        return {
            'total_operations': self.operation_buffer.size(),
            'user_clocks': {
                str(uid): {'sequence': c.sequence, 'lamport': c.lamport}
                for uid, c in self.user_clocks.items()
            },
            'max_lamport': max([c.lamport for c in self.user_clocks.values()], default=0)
        }
    
    def validate_operation_order(
        self,
        operation_id: str,
        user_id: int,
        client_sequence: int
    ) -> Tuple[bool, str]:
        
        clock = self.get_or_create_clock(user_id)
        
        expected = clock.sequence + 1
        
        if client_sequence == expected:
            return True, 'OK'
        elif client_sequence < expected:
            if operation_id in self.committed_ids:
                return False, 'DUPLICATE'
            return True, 'OUT_OF_ORDER'
        else:
            return False, 'FUTURE'
    
    def get_missing_operations(
        self,
        known_operation_ids: List[str],
        client_max_lamport: int
    ) -> List[WhiteboardOperation]:
        return self.operation_buffer.get_missing(known_operation_ids)
    
    def create_checkpoint(self) -> Dict:
        all_ops = self.operation_buffer.get_all_sorted()
        
        checkpoint = {
            'room_id': self.room_id,
            'timestamp': timezone.now().isoformat(),
            'operations': [op.to_dict() for op in all_ops],
            'sync_state': self.get_sync_state()
        }
        
        return checkpoint
    
    def restore_from_checkpoint(self, checkpoint: Dict):
        self.operation_buffer.clear()
        self.committed_ids.clear()
        self.user_clocks.clear()
        
        for op_data in checkpoint.get('operations', []):
            op = WhiteboardOperation.from_dict(op_data)
            self.operation_buffer.add(op)
            self.committed_ids.add(op.operation_id)
            
            clock = self.get_or_create_clock(op.user_id)
            clock.sequence = max(clock.sequence, op.version.sequence)
            clock.lamport = max(clock.lamport, op.version.lamport_timestamp)
        
        self._save_to_cache()
    
    def clear(self):
        self.operation_buffer.clear()
        self.committed_ids.clear()
        self.user_clocks.clear()
        cache.delete(self._get_cache_key())
    
    @classmethod
    def get_room_manager(cls, room_id: str) -> 'WhiteboardSyncManagerV2':
        return cls(room_id)
    
    @classmethod
    def clear_room(cls, room_id: str):
        if room_id in cls._instances:
            cls._instances[room_id].clear()
            del cls._instances[room_id]


class ConflictResolver:
    @staticmethod
    def resolve_draw_operations(
        op1: WhiteboardOperation,
        op2: WhiteboardOperation
    ) -> List[WhiteboardOperation]:
        if op1.version == op2.version:
            return [op1, op2]
        
        if op1.version < op2.version:
            return [op1, op2]
        else:
            return [op2, op1]
    
    @staticmethod
    def resolve_clear_operations(
        clear_op: WhiteboardOperation,
        other_ops: List[WhiteboardOperation]
    ) -> List[WhiteboardOperation]:
        result = []
        for op in other_ops:
            if op.version < clear_op.version:
                continue
            result.append(op)
        
        return [clear_op] + result
    
    @staticmethod
    def merge_operations(
        local_ops: List[WhiteboardOperation],
        remote_ops: List[WhiteboardOperation]
    ) -> List[WhiteboardOperation]:
        merged = {}
        
        for op in local_ops + remote_ops:
            merged[op.operation_id] = op
        
        sorted_ops = sorted(merged.values(), key=lambda x: x.version)
        
        return sorted_ops
