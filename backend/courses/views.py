from rest_framework import generics, permissions, status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django_filters.rest_framework import DjangoFilterBackend
from .models import CourseCategory, Course, Lesson, Enrollment, LessonProgress
from .serializers import (
    CourseCategorySerializer,
    CourseListSerializer,
    CourseDetailSerializer,
    CourseCreateSerializer,
    LessonSerializer,
    EnrollmentSerializer,
    LessonProgressSerializer
)


class IsTeacherOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and request.user.is_teacher

    def has_object_permission(self, request, view, obj):
        if request.method in permissions.SAFE_METHODS:
            return True
        if hasattr(obj, 'teacher'):
            return obj.teacher == request.user
        return False


class CourseCategoryViewSet(viewsets.ModelViewSet):
    queryset = CourseCategory.objects.all()
    serializer_class = CourseCategorySerializer
    permission_classes = [IsTeacherOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['is_active', 'parent']


class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.select_related('teacher', 'category').all()
    permission_classes = [IsTeacherOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'course_type', 'category', 'teacher', 'is_featured', 'is_free']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return CourseListSerializer
        elif self.action in ['create', 'update', 'partial_update']:
            return CourseCreateSerializer
        return CourseDetailSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_authenticated or not self.request.user.is_teacher:
            queryset = queryset.filter(status='published')
        return queryset
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def enroll(self, request, pk=None):
        course = self.get_object()
        if not request.user.is_student:
            return Response(
                {'error': '只有学生可以报名课程'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if Enrollment.objects.filter(student=request.user, course=course).exists():
            return Response(
                {'error': '已经报名该课程'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if course.max_students and course.students_count >= course.max_students:
            return Response(
                {'error': '课程已满'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        enrollment = Enrollment.objects.create(student=request.user, course=course)
        course.students_count += 1
        course.save()
        
        return Response(EnrollmentSerializer(enrollment).data, status=status.HTTP_201_CREATED)
    
    @action(detail=False, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def my_courses(self, request):
        user = request.user
        if user.is_teacher:
            courses = Course.objects.filter(teacher=user)
        elif user.is_student:
            enrollments = Enrollment.objects.filter(student=user).select_related('course')
            courses = [e.course for e in enrollments]
        else:
            courses = Course.objects.all()
        
        serializer = CourseListSerializer(courses, many=True)
        return Response(serializer.data)


class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.select_related('course').all()
    serializer_class = LessonSerializer
    permission_classes = [IsTeacherOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['course', 'lesson_type', 'is_published']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        if not self.request.user.is_authenticated or not self.request.user.is_teacher:
            queryset = queryset.filter(is_published=True)
        return queryset
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def mark_progress(self, request, pk=None):
        lesson = self.get_object()
        student = request.user
        
        if not student.is_student:
            return Response(
                {'error': '只有学生可以记录进度'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        progress, created = LessonProgress.objects.get_or_create(
            student=student,
            lesson=lesson
        )
        
        watch_duration = request.data.get('watch_duration', 0)
        is_completed = request.data.get('is_completed', False)
        
        if watch_duration > progress.watch_duration:
            progress.watch_duration = watch_duration
        progress.last_watch_position = request.data.get('last_watch_position', progress.last_watch_position)
        
        if is_completed and not progress.is_completed:
            progress.is_completed = True
            from django.utils import timezone
            progress.completed_at = timezone.now()
            
            enrollment = Enrollment.objects.filter(
                student=student,
                course=lesson.course
            ).first()
            if enrollment:
                total_lessons = lesson.course.lessons.filter(is_published=True).count()
                completed_lessons = LessonProgress.objects.filter(
                    student=student,
                    lesson__course=lesson.course,
                    is_completed=True
                ).count()
                enrollment.completed_lessons = completed_lessons
                enrollment.progress = (completed_lessons / total_lessons) * 100 if total_lessons > 0 else 0
                enrollment.save()
        
        progress.save()
        return Response(LessonProgressSerializer(progress).data)


class EnrollmentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = EnrollmentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        if user.is_student:
            return Enrollment.objects.filter(student=user).select_related('course', 'student')
        elif user.is_teacher:
            return Enrollment.objects.filter(
                course__teacher=user
            ).select_related('course', 'student')
        return Enrollment.objects.none()
