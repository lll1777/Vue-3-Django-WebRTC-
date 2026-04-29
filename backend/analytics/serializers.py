from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    LearningActivity, DailyStudyRecord, CourseAnalytics,
    StudentAnalytics, TeacherAnalytics, LearningPath, SkillProgress
)

User = get_user_model()


class UserMiniSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'full_name', 'avatar']

    def get_full_name(self, obj):
        return f'{obj.first_name} {obj.last_name}'.strip()


class LearningActivitySerializer(serializers.ModelSerializer):
    activity_type_display = serializers.CharField(source='get_activity_type_display', read_only=True)
    user = UserMiniSerializer(read_only=True)

    class Meta:
        model = LearningActivity
        fields = [
            'id', 'user', 'activity_type', 'activity_type_display',
            'course', 'lesson', 'assignment', 'exam', 'room',
            'duration', 'score', 'metadata', 'ip_address', 'user_agent', 'timestamp'
        ]
        read_only_fields = ['id', 'user', 'timestamp']


class DailyStudyRecordSerializer(serializers.ModelSerializer):
    user = UserMiniSerializer(read_only=True)

    class Meta:
        model = DailyStudyRecord
        fields = [
            'id', 'user', 'date', 'total_study_time', 'active_time',
            'idle_time', 'lessons_completed', 'assignments_submitted',
            'exams_taken', 'rooms_joined', 'chat_messages', 'interactions',
            'focus_score', 'efficiency_score', 'metadata', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class CourseAnalyticsSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseAnalytics
        fields = [
            'id', 'course', 'total_students', 'active_students',
            'completed_students', 'dropped_students', 'average_progress',
            'average_score', 'pass_rate', 'total_study_hours',
            'average_study_hours', 'total_lessons_completed',
            'total_assignments_submitted', 'total_exams_taken',
            'engagement_score', 'satisfaction_score', 'weekly_trend',
            'daily_heatmap', 'metadata', 'last_updated'
        ]
        read_only_fields = ['id', 'course', 'last_updated']


class StudentAnalyticsSerializer(serializers.ModelSerializer):
    student = UserMiniSerializer(read_only=True)

    class Meta:
        model = StudentAnalytics
        fields = [
            'id', 'student', 'total_courses_enrolled', 'courses_in_progress',
            'courses_completed', 'total_study_hours', 'average_daily_study',
            'total_lessons_completed', 'total_assignments_submitted',
            'assignments_on_time', 'assignments_late', 'total_exams_taken',
            'exams_passed', 'average_assignment_score', 'average_exam_score',
            'overall_gpa', 'engagement_score', 'focus_score', 'efficiency_score',
            'learning_style', 'peak_study_times', 'weekly_pattern',
            'strengths', 'weaknesses', 'recommendations', 'streak_days',
            'longest_streak', 'risk_level', 'metadata', 'last_updated'
        ]
        read_only_fields = ['id', 'student', 'last_updated']


class TeacherAnalyticsSerializer(serializers.ModelSerializer):
    teacher = UserMiniSerializer(read_only=True)

    class Meta:
        model = TeacherAnalytics
        fields = [
            'id', 'teacher', 'total_courses_taught', 'total_students',
            'total_teaching_hours', 'average_class_size', 'average_course_rating',
            'student_satisfaction', 'average_assignment_turnaround',
            'assignments_graded', 'exams_graded', 'total_live_sessions',
            'average_attendance_rate', 'average_interaction_rate',
            'course_completion_rate', 'average_student_progress',
            'teaching_effectiveness', 'engagement_score', 'peak_teaching_times',
            'weekly_schedule', 'strengths', 'areas_for_improvement',
            'metadata', 'last_updated'
        ]
        read_only_fields = ['id', 'teacher', 'last_updated']


class LearningPathSerializer(serializers.ModelSerializer):
    user = UserMiniSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = LearningPath
        fields = [
            'id', 'user', 'name', 'description', 'courses',
            'current_course_index', 'status', 'status_display',
            'progress', 'estimated_total_hours', 'actual_hours_spent',
            'prerequisites_met', 'prerequisites', 'goals', 'milestones',
            'metadata', 'started_at', 'completed_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']


class SkillProgressSerializer(serializers.ModelSerializer):
    user = UserMiniSerializer(read_only=True)
    level_display = serializers.CharField(source='get_level_display', read_only=True)

    class Meta:
        model = SkillProgress
        fields = [
            'id', 'user', 'skill_name', 'skill_category', 'level',
            'level_display', 'proficiency', 'experience_points',
            'courses_taken', 'assessments_passed', 'practice_hours',
            'last_practiced', 'strengths', 'areas_to_improve',
            'metadata', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'user', 'created_at', 'updated_at']
