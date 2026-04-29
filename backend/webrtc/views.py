from rest_framework import generics, permissions, status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from .models import (
    Room, Participant, Whiteboard, WhiteboardPage, 
    WhiteboardElement, RoomMessage, StreamRecord
)
from .serializers import (
    RoomSerializer, RoomCreateSerializer, RoomDetailSerializer,
    ParticipantSerializer, WhiteboardSerializer, WhiteboardPageSerializer,
    WhiteboardElementSerializer, RoomMessageSerializer, StreamRecordSerializer,
    ICEConfigSerializer
)
from courses.models import Lesson


class IsTeacherOrParticipant(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_teacher:
            return True
        if isinstance(obj, Room):
            return Participant.objects.filter(
                room=obj,
                user=request.user,
                status__in=['joined', 'left']
            ).exists()
        return False


class RoomViewSet(viewsets.ModelViewSet):
    queryset = Room.objects.select_related('teacher', 'lesson').all()
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrParticipant]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'room_type', 'teacher', 'lesson']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return RoomCreateSerializer
        elif self.action == 'retrieve':
            return RoomDetailSerializer
        return RoomSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            return queryset
        elif user.is_student:
            participant_room_ids = Participant.objects.filter(
                user=user
            ).values_list('room_id', flat=True)
            return queryset.filter(id__in=participant_room_ids)
        return queryset.none()
    
    @transaction.atomic
    def perform_create(self, serializer):
        room = serializer.save()
        
        Whiteboard.objects.create(room=room, name='主白板')
        
        lesson_id = self.request.data.get('lesson')
        if lesson_id:
            try:
                lesson = Lesson.objects.get(id=lesson_id)
                lesson.room_id = str(room.id)
                lesson.save()
            except Lesson.DoesNotExist:
                pass
        
        return room
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def join(self, request, pk=None):
        room = self.get_object()
        
        if room.status == Room.Status.ENDED:
            return Response(
                {'error': '房间已结束'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        participant, created = Participant.objects.get_or_create(
            room=room,
            user=request.user,
            defaults={
                'role': 'host' if request.user == room.teacher else 'participant',
                'status': 'joined'
            }
        )
        
        if not created:
            participant.status = 'joined'
            participant.save()
        
        room.current_participants = Participant.objects.filter(
            room=room,
            status='joined'
        ).count()
        room.save()
        
        return Response({
            'room_id': str(room.id),
            'participant': ParticipantSerializer(participant).data,
            'websocket_url': f'/ws/room/{room.id}/'
        })
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def leave(self, request, pk=None):
        room = self.get_object()
        
        try:
            participant = Participant.objects.get(room=room, user=request.user)
            participant.status = 'left'
            participant.leave_time = timezone.now()
            if participant.join_time:
                duration = (participant.leave_time - participant.join_time).total_seconds()
                participant.duration = int(duration)
            participant.save()
            
            room.current_participants = Participant.objects.filter(
                room=room,
                status='joined'
            ).count()
            room.save()
            
            return Response({'message': '已离开房间'})
        except Participant.DoesNotExist:
            return Response(
                {'error': '未加入该房间'},
                status=status.HTTP_404_NOT_FOUND
            )
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def start(self, request, pk=None):
        room = self.get_object()
        
        if request.user != room.teacher:
            return Response(
                {'error': '只有主持人可以开始房间'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        room.status = Room.Status.LIVE
        room.actual_start = timezone.now()
        room.save()
        
        return Response(RoomDetailSerializer(room).data)
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def end(self, request, pk=None):
        room = self.get_object()
        
        if request.user != room.teacher:
            return Response(
                {'error': '只有主持人可以结束房间'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        room.status = Room.Status.ENDED
        room.actual_end = timezone.now()
        room.save()
        
        Participant.objects.filter(room=room, status='joined').update(
            status='left',
            leave_time=timezone.now()
        )
        
        return Response(RoomDetailSerializer(room).data)
    
    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def ice_config(self, request, pk=None):
        config = {
            'ice_servers': [
                {'urls': 'stun:stun.l.google.com:19302'},
                {'urls': 'stun:stun1.l.google.com:19302'},
                {'urls': 'stun:stun2.l.google.com:19302'},
                {'urls': 'stun:stun3.l.google.com:19302'},
                {'urls': 'stun:stun4.l.google.com:19302'},
            ],
            'ice_transport_policy': 'all',
            'bundle_policy': 'balanced',
            'rtcp_mux_policy': 'require'
        }
        
        return Response(config)
    
    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def participants(self, request, pk=None):
        room = self.get_object()
        participants = Participant.objects.filter(
            room=room
        ).select_related('user')
        
        serializer = ParticipantSerializer(participants, many=True)
        return Response(serializer.data)


class WhiteboardViewSet(viewsets.ModelViewSet):
    queryset = Whiteboard.objects.select_related('room', 'locked_by').all()
    serializer_class = WhiteboardSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            return queryset
        elif user.is_student:
            participant_room_ids = Participant.objects.filter(
                user=user
            ).values_list('room_id', flat=True)
            return queryset.filter(room_id__in=participant_room_ids)
        return queryset.none()
    
    @action(detail=True, methods=['post'])
    def add_page(self, request, pk=None):
        whiteboard = self.get_object()
        
        if whiteboard.is_locked and request.user != whiteboard.locked_by:
            return Response(
                {'error': '白板已锁定'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        page = WhiteboardPage.objects.create(
            whiteboard=whiteboard,
            page_number=whiteboard.total_pages + 1
        )
        whiteboard.total_pages += 1
        whiteboard.save()
        
        return Response(WhiteboardPageSerializer(page).data)
    
    @action(detail=True, methods=['post'])
    def lock(self, request, pk=None):
        whiteboard = self.get_object()
        
        if not request.user.is_teacher:
            return Response(
                {'error': '只有教师可以锁定白板'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        whiteboard.is_locked = True
        whiteboard.locked_by = request.user
        whiteboard.save()
        
        return Response(WhiteboardSerializer(whiteboard).data)
    
    @action(detail=True, methods=['post'])
    def unlock(self, request, pk=None):
        whiteboard = self.get_object()
        
        if not request.user.is_teacher:
            return Response(
                {'error': '只有教师可以解锁白板'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        whiteboard.is_locked = False
        whiteboard.locked_by = None
        whiteboard.save()
        
        return Response(WhiteboardSerializer(whiteboard).data)


class RoomMessageViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = RoomMessageSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        room_id = self.kwargs.get('room_pk')
        return RoomMessage.objects.filter(
            room_id=room_id
        ).select_related('sender', 'recipient').order_by('created_at')


class ParticipantViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ParticipantSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        room_id = self.kwargs.get('room_pk')
        return Participant.objects.filter(
            room_id=room_id
        ).select_related('user').order_by('join_time')
