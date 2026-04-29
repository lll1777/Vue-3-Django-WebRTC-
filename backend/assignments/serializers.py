from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Assignment, AssignmentQuestion, Submission, 
    SubmissionComment, PeerReview
)

User = get_user_model()


class UserMiniSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'full_name', 'avatar']

    def get_full_name(self, obj):
        return f'{obj.first_name} {obj.last_name}'.strip()


class AssignmentQuestionSerializer(serializers.ModelSerializer):
    question_type_display = serializers.CharField(source='get_question_type_display', read_only=True)

    class Meta:
        model = AssignmentQuestion
        fields = [
            'id', 'assignment', 'question_type', 'question_type_display',
            'order', 'content', 'explanation', 'options', 'correct_answer',
            'score', 'difficulty', 'is_required', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'assignment', 'created_at', 'updated_at']


class AssignmentQuestionForStudentSerializer(serializers.ModelSerializer):
    question_type_display = serializers.CharField(source='get_question_type_display', read_only=True)

    class Meta:
        model = AssignmentQuestion
        fields = [
            'id', 'assignment', 'question_type', 'question_type_display',
            'order', 'content', 'options', 'score', 'difficulty', 'is_required'
        ]
        read_only_fields = ['id', 'assignment']


class AssignmentSerializer(serializers.ModelSerializer):
    teacher = UserMiniSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    assignment_type_display = serializers.CharField(source='get_assignment_type_display', read_only=True)

    class Meta:
        model = Assignment
        fields = [
            'id', 'title', 'description', 'course', 'lesson', 'teacher',
            'assignment_type', 'assignment_type_display', 'status', 'status_display',
            'total_score', 'passing_score', 'due_date', 'late_submission_allowed',
            'late_penalty_percent', 'allow_resubmission', 'max_resubmissions',
            'is_peer_review', 'attachments', 'tags',
            'created_at', 'updated_at', 'published_at'
        ]
        read_only_fields = ['id', 'teacher', 'created_at', 'updated_at', 'published_at']


class AssignmentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Assignment
        fields = [
            'title', 'description', 'course', 'lesson', 'assignment_type',
            'status', 'total_score', 'passing_score', 'due_date',
            'late_submission_allowed', 'late_penalty_percent',
            'allow_resubmission', 'max_resubmissions', 'is_peer_review',
            'attachments', 'tags'
        ]

    def create(self, validated_data):
        validated_data['teacher'] = self.context['request'].user
        return super().create(validated_data)


class AssignmentDetailSerializer(AssignmentSerializer):
    questions = serializers.SerializerMethodField()
    submission_count = serializers.IntegerField(read_only=True)
    graded_count = serializers.IntegerField(read_only=True)
    average_score = serializers.FloatField(read_only=True)

    class Meta(AssignmentSerializer.Meta):
        fields = AssignmentSerializer.Meta.fields + [
            'questions', 'submission_count', 'graded_count', 'average_score'
        ]

    def get_questions(self, obj):
        user = self.context['request'].user
        if user.is_teacher:
            return AssignmentQuestionSerializer(obj.questions.all(), many=True).data
        else:
            return AssignmentQuestionForStudentSerializer(obj.questions.all(), many=True).data


class SubmissionSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)
    grader = UserMiniSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Submission
        fields = [
            'id', 'assignment', 'student', 'status', 'status_display',
            'submission_count', 'answers', 'attachments', 'comment',
            'score', 'max_score', 'percentage', 'is_passed',
            'grader', 'grading_comment', 'grading_details',
            'submitted_at', 'graded_at', 'returned_at',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'assignment', 'student', 'status', 'score', 'max_score',
            'percentage', 'is_passed', 'grader', 'grading_details',
            'submitted_at', 'graded_at', 'returned_at', 'created_at', 'updated_at'
        ]


class SubmissionForGradingSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)
    assignment_title = serializers.CharField(source='assignment.title', read_only=True)

    class Meta:
        model = Submission
        fields = [
            'id', 'student', 'assignment_title', 'status',
            'submission_count', 'answers', 'attachments', 'comment',
            'score', 'max_score', 'grading_comment', 'grading_details',
            'submitted_at', 'graded_at'
        ]
        read_only_fields = [
            'id', 'student', 'assignment_title', 'status',
            'submission_count', 'answers', 'attachments', 'comment',
            'max_score', 'submitted_at', 'graded_at'
        ]


class SubmissionCommentSerializer(serializers.ModelSerializer):
    author = UserMiniSerializer(read_only=True)
    replies = serializers.SerializerMethodField()

    class Meta:
        model = SubmissionComment
        fields = [
            'id', 'submission', 'author', 'question', 'content',
            'attachments', 'is_private', 'parent', 'replies',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'submission', 'author', 'created_at', 'updated_at']

    def get_replies(self, obj):
        if obj.replies.exists():
            return SubmissionCommentSerializer(obj.replies.all(), many=True).data
        return []


class PeerReviewSerializer(serializers.ModelSerializer):
    reviewer = UserMiniSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = PeerReview
        fields = [
            'id', 'submission', 'reviewer', 'status', 'status_display',
            'scores', 'total_score', 'comment', 'suggestions',
            'appeal_comment', 'appeal_resolved', 'appeal_resolved_by',
            'started_at', 'completed_at', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'submission', 'reviewer', 'status_display',
            'appeal_resolved_by', 'started_at', 'completed_at',
            'created_at', 'updated_at'
        ]
