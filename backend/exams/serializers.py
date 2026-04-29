from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Exam, ExamQuestion, ExamSession, MonitoringEvent,
    ProctoringSession, ExamAnswer
)

User = get_user_model()


class UserMiniSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'full_name', 'avatar']

    def get_full_name(self, obj):
        return f'{obj.first_name} {obj.last_name}'.strip()


class ExamQuestionSerializer(serializers.ModelSerializer):
    question_type_display = serializers.CharField(source='get_question_type_display', read_only=True)
    difficulty_display = serializers.CharField(source='get_difficulty_display', read_only=True)

    class Meta:
        model = ExamQuestion
        fields = [
            'id', 'exam', 'question_type', 'question_type_display',
            'difficulty', 'difficulty_display', 'order', 'content',
            'explanation', 'options', 'correct_answer', 'score',
            'partial_score', 'is_required', 'tags',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'exam', 'created_at', 'updated_at']


class ExamQuestionForStudentSerializer(serializers.ModelSerializer):
    question_type_display = serializers.CharField(source='get_question_type_display', read_only=True)
    difficulty_display = serializers.CharField(source='get_difficulty_display', read_only=True)

    class Meta:
        model = ExamQuestion
        fields = [
            'id', 'exam', 'question_type', 'question_type_display',
            'difficulty', 'difficulty_display', 'order', 'content',
            'options', 'score', 'is_required'
        ]
        read_only_fields = ['id', 'exam']


class ExamSerializer(serializers.ModelSerializer):
    teacher = UserMiniSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    exam_type_display = serializers.CharField(source='get_exam_type_display', read_only=True)

    class Meta:
        model = Exam
        fields = [
            'id', 'title', 'description', 'course', 'teacher',
            'exam_type', 'exam_type_display', 'status', 'status_display',
            'total_score', 'passing_score', 'duration_minutes',
            'buffer_time_minutes', 'scheduled_start', 'scheduled_end',
            'allow_late_entry', 'late_entry_threshold', 'allow_pause',
            'max_pauses', 'shuffle_questions', 'shuffle_options',
            'one_question_at_a_time', 'allow_going_back',
            'show_result_immediately', 'show_correct_answers',
            'require_password', 'ip_restriction', 'allowed_ips',
            'webcam_required', 'microphone_required', 'screen_share_required',
            'tab_switch_limit', 'tab_switch_penalty',
            'face_detection_enabled', 'object_detection_enabled',
            'audio_monitoring_enabled', 'auto_submit_on_violation',
            'violation_threshold', 'tags', 'attachments',
            'created_at', 'updated_at', 'published_at'
        ]
        read_only_fields = ['id', 'teacher', 'created_at', 'updated_at', 'published_at']


class ExamCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Exam
        fields = [
            'title', 'description', 'course', 'exam_type', 'status',
            'total_score', 'passing_score', 'duration_minutes',
            'buffer_time_minutes', 'scheduled_start', 'scheduled_end',
            'allow_late_entry', 'late_entry_threshold', 'allow_pause',
            'max_pauses', 'shuffle_questions', 'shuffle_options',
            'one_question_at_a_time', 'allow_going_back',
            'show_result_immediately', 'show_correct_answers',
            'require_password', 'password', 'ip_restriction', 'allowed_ips',
            'webcam_required', 'microphone_required', 'screen_share_required',
            'tab_switch_limit', 'tab_switch_penalty',
            'face_detection_enabled', 'object_detection_enabled',
            'audio_monitoring_enabled', 'auto_submit_on_violation',
            'violation_threshold', 'tags', 'attachments'
        ]

    def create(self, validated_data):
        validated_data['teacher'] = self.context['request'].user
        return super().create(validated_data)


class ExamDetailSerializer(ExamSerializer):
    questions = serializers.SerializerMethodField()
    session_count = serializers.IntegerField(read_only=True)
    average_score = serializers.FloatField(read_only=True)
    pass_rate = serializers.FloatField(read_only=True)

    class Meta(ExamSerializer.Meta):
        fields = ExamSerializer.Meta.fields + [
            'questions', 'session_count', 'average_score', 'pass_rate'
        ]

    def get_questions(self, obj):
        user = self.context['request'].user
        if user.is_teacher:
            return ExamQuestionSerializer(obj.questions.all(), many=True).data
        else:
            return ExamQuestionForStudentSerializer(obj.questions.all(), many=True).data


class ExamSessionSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)
    graded_by = UserMiniSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = ExamSession
        fields = [
            'id', 'exam', 'student', 'status', 'status_display',
            'session_token', 'ip_address', 'start_time', 'end_time',
            'actual_duration', 'pause_count', 'total_pause_duration',
            'tab_switch_count', 'violation_count',
            'score', 'max_score', 'percentage', 'is_passed',
            'auto_submitted', 'submit_reason',
            'graded_by', 'graded_at', 'grading_comment',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'exam', 'student', 'status', 'session_token',
            'ip_address', 'start_time', 'end_time', 'actual_duration',
            'pause_count', 'total_pause_duration', 'tab_switch_count',
            'violation_count', 'score', 'max_score', 'percentage',
            'is_passed', 'auto_submitted', 'submit_reason',
            'graded_by', 'graded_at', 'created_at', 'updated_at'
        ]


class ExamSessionForGradingSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)
    exam_title = serializers.CharField(source='exam.title', read_only=True)

    class Meta:
        model = ExamSession
        fields = [
            'id', 'student', 'exam_title', 'status',
            'actual_duration', 'tab_switch_count', 'violation_count',
            'answers', 'score', 'max_score', 'percentage', 'is_passed',
            'graded_at', 'grading_comment'
        ]
        read_only_fields = [
            'id', 'student', 'exam_title', 'status',
            'actual_duration', 'tab_switch_count', 'violation_count',
            'answers', 'max_score', 'graded_at'
        ]


class MonitoringEventSerializer(serializers.ModelSerializer):
    event_type_display = serializers.CharField(source='get_event_type_display', read_only=True)
    severity_display = serializers.CharField(source='get_severity_display', read_only=True)
    flagged_by = UserMiniSerializer(read_only=True)
    reviewed_by = UserMiniSerializer(read_only=True)

    class Meta:
        model = MonitoringEvent
        fields = [
            'id', 'session', 'event_type', 'event_type_display',
            'severity', 'severity_display', 'title', 'description',
            'metadata', 'screenshot', 'video_clip',
            'is_flagged', 'flagged_by', 'flag_reason',
            'is_reviewed', 'reviewed_by', 'review_comment',
            'timestamp'
        ]
        read_only_fields = [
            'id', 'session', 'event_type', 'timestamp'
        ]


class ProctoringSessionSerializer(serializers.ModelSerializer):
    proctor = UserMiniSerializer(read_only=True)

    class Meta:
        model = ProctoringSession
        fields = [
            'id', 'exam_session', 'proctor', 'is_live_proctoring',
            'is_ai_proctoring', 'ai_confidence_score', 'ai_risk_level',
            'proctor_notes', 'proctor_rating', 'snapshot_interval',
            'snapshots', 'video_recording_url', 'audio_recording_url',
            'screen_recording_url', 'warnings_issued', 'interventions_made',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'exam_session', 'created_at', 'updated_at'
        ]


class ExamAnswerSerializer(serializers.ModelSerializer):
    class Meta:
        model = ExamAnswer
        fields = [
            'id', 'session', 'question', 'answer', 'is_blank',
            'score', 'max_score', 'is_correct', 'is_partial',
            'time_spent', 'attempts', 'is_flagged', 'flag_reason',
            'grading_comment', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'session', 'question', 'created_at', 'updated_at'
        ]
