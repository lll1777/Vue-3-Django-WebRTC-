from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Room, Participant, Whiteboard, WhiteboardPage, 
    WhiteboardElement, RoomMessage, StreamRecord
)

User = get_user_model()


class UserMiniSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'full_name', 'avatar']

    def get_full_name(self, obj):
        return f'{obj.first_name} {obj.last_name}'.strip()


class RoomSerializer(serializers.ModelSerializer):
    teacher = UserMiniSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    room_type_display = serializers.CharField(source='get_room_type_display', read_only=True)

    class Meta:
        model = Room
        fields = [
            'id', 'name', 'room_type', 'room_type_display', 'teacher', 
            'lesson', 'exam', 'status', 'status_display',
            'max_participants', 'current_participants',
            'scheduled_start', 'scheduled_end', 'actual_start', 'actual_end',
            'is_recording', 'recording_url', 'room_config',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'teacher', 'current_participants', 'created_at', 'updated_at']


class RoomCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Room
        fields = [
            'name', 'room_type', 'lesson', 'exam', 'max_participants',
            'scheduled_start', 'scheduled_end', 'is_recording', 'room_config'
        ]

    def create(self, validated_data):
        validated_data['teacher'] = self.context['request'].user
        return super().create(validated_data)


class ParticipantSerializer(serializers.ModelSerializer):
    user = UserMiniSerializer(read_only=True)
    role_display = serializers.CharField(source='get_role_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Participant
        fields = [
            'id', 'room', 'user', 'role', 'role_display', 'status', 'status_display',
            'stream_id', 'peer_id', 'audio_enabled', 'video_enabled',
            'screen_sharing', 'hand_raised', 'hand_raised_time',
            'is_muted', 'is_visible', 'join_time', 'leave_time',
            'duration', 'last_active'
        ]
        read_only_fields = ['id', 'room', 'user', 'join_time', 'last_active']


class WhiteboardPageSerializer(serializers.ModelSerializer):
    class Meta:
        model = WhiteboardPage
        fields = [
            'id', 'whiteboard', 'page_number', 'background_image',
            'background_color', 'elements', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'whiteboard', 'created_at', 'updated_at']


class WhiteboardSerializer(serializers.ModelSerializer):
    pages = WhiteboardPageSerializer(many=True, read_only=True)
    locked_by = UserMiniSerializer(read_only=True)

    class Meta:
        model = Whiteboard
        fields = [
            'id', 'room', 'name', 'background_color', 'current_page',
            'total_pages', 'is_locked', 'locked_by', 'pages',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'room', 'created_at', 'updated_at']


class WhiteboardElementSerializer(serializers.ModelSerializer):
    created_by = UserMiniSerializer(read_only=True)
    element_type_display = serializers.CharField(source='get_element_type_display', read_only=True)

    class Meta:
        model = WhiteboardElement
        fields = [
            'id', 'page', 'element_type', 'element_type_display', 'element_id',
            'data', 'color', 'stroke_width', 'opacity',
            'x', 'y', 'width', 'height', 'rotation',
            'created_by', 'is_removed', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'page', 'created_by', 'created_at', 'updated_at']


class RoomMessageSerializer(serializers.ModelSerializer):
    sender = UserMiniSerializer(read_only=True)
    recipient = UserMiniSerializer(read_only=True)
    message_type_display = serializers.CharField(source='get_message_type_display', read_only=True)

    class Meta:
        model = RoomMessage
        fields = [
            'id', 'room', 'sender', 'message_type', 'message_type_display',
            'content', 'attachments', 'is_private', 'recipient',
            'is_read', 'read_at', 'created_at'
        ]
        read_only_fields = ['id', 'room', 'sender', 'created_at']


class StreamRecordSerializer(serializers.ModelSerializer):
    participant = ParticipantSerializer(read_only=True)
    stream_type_display = serializers.CharField(source='get_stream_type_display', read_only=True)
    quality_display = serializers.CharField(source='get_quality_display', read_only=True)

    class Meta:
        model = StreamRecord
        fields = [
            'id', 'participant', 'stream_type', 'stream_type_display',
            'stream_id', 'quality', 'quality_display', 'bitrate', 'fps',
            'ice_servers', 'ice_candidates', 'sdp_offer', 'sdp_answer',
            'is_active', 'started_at', 'ended_at', 'duration'
        ]
        read_only_fields = ['id', 'participant', 'started_at', 'ended_at', 'duration']


class RoomDetailSerializer(RoomSerializer):
    participants = ParticipantSerializer(many=True, read_only=True)
    whiteboard = WhiteboardSerializer(read_only=True)

    class Meta(RoomSerializer.Meta):
        fields = RoomSerializer.Meta.fields + ['participants', 'whiteboard']


class RoomJoinSerializer(serializers.Serializer):
    room_id = serializers.UUIDField()
    user_id = serializers.IntegerField(required=False)


class ICEConfigSerializer(serializers.Serializer):
    ice_servers = serializers.ListField(
        child=serializers.DictField(
            child=serializers.CharField()
        )
    )
    ice_transport_policy = serializers.CharField(default='all')
    bundle_policy = serializers.CharField(default='balanced')
    rtcp_mux_policy = serializers.CharField(default='require')
