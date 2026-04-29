from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import CourseCategory, Course, Lesson, Enrollment, LessonProgress

User = get_user_model()


class CourseCategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseCategory
        fields = ['id', 'name', 'slug', 'parent', 'description', 'icon', 'order', 'is_active']


class TeacherMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'avatar']


class CourseListSerializer(serializers.ModelSerializer):
    teacher = TeacherMiniSerializer(read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    course_type_display = serializers.CharField(source='get_course_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'short_description', 'teacher', 'category', 
            'category_name', 'course_type', 'course_type_display', 'status', 
            'status_display', 'thumbnail', 'price', 'original_price', 'total_hours',
            'total_lessons', 'students_count', 'rating', 'is_featured', 'is_free',
            'start_date', 'tags', 'created_at'
        ]


class CourseDetailSerializer(serializers.ModelSerializer):
    teacher = TeacherMiniSerializer(read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    course_type_display = serializers.CharField(source='get_course_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Course
        fields = [
            'id', 'title', 'slug', 'description', 'short_description', 'teacher', 
            'category', 'category_name', 'course_type', 'course_type_display', 
            'status', 'status_display', 'thumbnail', 'price', 'original_price', 
            'total_hours', 'total_lessons', 'students_count', 'max_students', 
            'rating', 'is_featured', 'is_free', 'start_date', 'end_date', 
            'syllabus', 'prerequisites', 'learning_outcomes', 'tags', 
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'slug', 'teacher', 'created_at', 'updated_at']


class LessonSerializer(serializers.ModelSerializer):
    lesson_type_display = serializers.CharField(source='get_lesson_type_display', read_only=True)
    
    class Meta:
        model = Lesson
        fields = [
            'id', 'course', 'title', 'description', 'lesson_type', 'lesson_type_display',
            'video_url', 'video_duration', 'room_id', 'live_start_time', 'live_end_time',
            'is_recording', 'document_url', 'order', 'is_published', 'is_free',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']


class EnrollmentSerializer(serializers.ModelSerializer):
    student = TeacherMiniSerializer(read_only=True)
    course = CourseListSerializer(read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)

    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'course', 'status', 'status_display', 'progress',
            'completed_lessons', 'enrollment_date', 'last_active_date',
            'completion_date', 'final_grade', 'certificate_issued'
        ]
        read_only_fields = ['id', 'student', 'course', 'enrollment_date']


class LessonProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonProgress
        fields = [
            'id', 'student', 'lesson', 'is_completed', 'watch_duration',
            'last_watch_position', 'first_accessed', 'last_accessed', 'completed_at'
        ]
        read_only_fields = ['id', 'student', 'lesson', 'first_accessed', 'last_accessed']


class CourseCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = [
            'title', 'description', 'short_description', 'category', 'course_type',
            'status', 'thumbnail', 'price', 'original_price', 'total_hours',
            'total_lessons', 'max_students', 'is_featured', 'is_free',
            'start_date', 'end_date', 'syllabus', 'prerequisites',
            'learning_outcomes', 'tags'
        ]

    def create(self, validated_data):
        validated_data['teacher'] = self.context['request'].user
        return super().create(validated_data)
