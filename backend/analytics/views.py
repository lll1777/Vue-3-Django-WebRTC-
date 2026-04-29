from rest_framework import generics, permissions, status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django.db import models
from django.db.models import Count, Avg, Sum, Max, Min
from django.utils import timezone
from datetime import timedelta
from django_filters.rest_framework import DjangoFilterBackend
from .models import (
    LearningActivity, DailyStudyRecord, CourseAnalytics,
    StudentAnalytics, TeacherAnalytics, LearningPath, SkillProgress
)
from .serializers import (
    LearningActivitySerializer, DailyStudyRecordSerializer,
    CourseAnalyticsSerializer, StudentAnalyticsSerializer,
    TeacherAnalyticsSerializer, LearningPathSerializer,
    SkillProgressSerializer
)
from courses.models import Course, Enrollment, LessonProgress
from assignments.models import Assignment, Submission
from exams.models import Exam, ExamSession


class IsTeacherOrSelf(permissions.BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.user.is_teacher:
            return True
        if hasattr(obj, 'user'):
            return obj.user == request.user
        if hasattr(obj, 'student'):
            return obj.student == request.user
        if hasattr(obj, 'teacher'):
            return obj.teacher == request.user
        return False


class LearningActivityViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = LearningActivity.objects.select_related(
        'user', 'course', 'lesson'
    ).all()
    serializer_class = LearningActivitySerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrSelf]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user', 'activity_type', 'course', 'timestamp']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_student:
            queryset = queryset.filter(user=user)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def recent(self, request):
        user = request.user
        limit = int(request.query_params.get('limit', 20))
        
        activities = LearningActivity.objects.filter(
            user=user
        ).select_related('course', 'lesson').order_by('-timestamp')[:limit]
        
        serializer = self.get_serializer(activities, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        user = request.user
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        activities = LearningActivity.objects.filter(
            user=user,
            timestamp__gte=start_date
        )
        
        stats = {
            'total_activities': activities.count(),
            'total_duration': activities.aggregate(total=Sum('duration'))['total'] or 0,
            'by_type': list(
                activities.values('activity_type')
                .annotate(count=Count('id'), total_duration=Sum('duration'))
                .order_by('-count')
            ),
            'by_date': list(
                activities.extra({'date': 'date(timestamp)'})
                .values('date')
                .annotate(count=Count('id'), duration=Sum('duration'))
                .order_by('date')
            )
        }
        
        return Response(stats)


class DailyStudyRecordViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = DailyStudyRecord.objects.select_related('user').all()
    serializer_class = DailyStudyRecordSerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrSelf]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user', 'date']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_student:
            queryset = queryset.filter(user=user)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def weekly(self, request):
        user = request.user
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=6)
        
        records = DailyStudyRecord.objects.filter(
            user=user,
            date__range=[start_date, end_date]
        ).order_by('date')
        
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)
    
    @action(detail=False, methods=['get'])
    def monthly(self, request):
        user = request.user
        months = int(request.query_params.get('months', 3))
        end_date = timezone.now().date()
        start_date = end_date - timedelta(days=months * 30)
        
        records = DailyStudyRecord.objects.filter(
            user=user,
            date__range=[start_date, end_date]
        ).order_by('date')
        
        serializer = self.get_serializer(records, many=True)
        return Response(serializer.data)


class CourseAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = CourseAnalytics.objects.select_related('course').all()
    serializer_class = CourseAnalyticsSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            queryset = queryset.filter(course__teacher=user)
        
        return queryset
    
    @action(detail=True, methods=['get'])
    def detailed(self, request, pk=None):
        analytics = self.get_object()
        course = analytics.course
        
        enrollments = Enrollment.objects.filter(course=course)
        submissions = Submission.objects.filter(assignment__course=course)
        exam_sessions = ExamSession.objects.filter(exam__course=course)
        
        detailed_stats = {
            'basic': CourseAnalyticsSerializer(analytics).data,
            'enrollment_trend': list(
                enrollments.extra({'date': 'date(enrollment_date)'})
                .values('date')
                .annotate(count=Count('id'))
                .order_by('date')
            ),
            'progress_distribution': list(
                enrollments.values('progress')
                .annotate(count=Count('id'))
                .order_by('progress')
            ),
            'assignment_stats': {
                'total': submissions.count(),
                'graded': submissions.filter(status='graded').count(),
                'average_score': submissions.filter(status='graded').aggregate(
                    avg=Avg('score')
                )['avg'],
                'on_time_rate': submissions.filter(
                    status__in=['submitted', 'graded']
                ).exclude(
                    status='late'
                ).count() / submissions.count() if submissions.count() > 0 else 0
            },
            'exam_stats': {
                'total': exam_sessions.count(),
                'passed': exam_sessions.filter(is_passed=True).count(),
                'average_score': exam_sessions.filter(status='graded').aggregate(
                    avg=Avg('score')
                )['avg']
            },
            'student_progress': list(
                enrollments.select_related('student')
                .values('student__id', 'student__email', 'progress', 'completed_lessons')
                .order_by('-progress')
            )
        }
        
        return Response(detailed_stats)
    
    @action(detail=True, methods=['get'])
    def engagement(self, request, pk=None):
        analytics = self.get_object()
        course = analytics.course
        
        from webrtc.models import Participant, RoomMessage
        
        rooms = course.lessons.filter(room_id__isnull=False).values_list('room_id', flat=True)
        
        engagement_data = {
            'room_participations': Participant.objects.filter(
                room__id__in=rooms
            ).count(),
            'chat_messages': RoomMessage.objects.filter(
                room__id__in=rooms
            ).count(),
            'lesson_completion_rate': LessonProgress.objects.filter(
                lesson__course=course,
                is_completed=True
            ).count() / max(
                1, LessonProgress.objects.filter(lesson__course=course).count()
            )
        }
        
        return Response(engagement_data)


class StudentAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StudentAnalytics.objects.select_related('student').all()
    serializer_class = StudentAnalyticsSerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrSelf]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_student:
            queryset = queryset.filter(student=user)
        
        return queryset
    
    @action(detail=True, methods=['get'])
    def learning_overview(self, request, pk=None):
        analytics = self.get_object()
        student = analytics.student
        
        enrollments = Enrollment.objects.filter(student=student)
        submissions = Submission.objects.filter(student=student)
        exam_sessions = ExamSession.objects.filter(student=student)
        
        overview = {
            'analytics': StudentAnalyticsSerializer(analytics).data,
            'current_courses': list(
                enrollments.filter(status='enrolled').select_related('course')
                .values('course__id', 'course__title', 'progress', 'enrollment_date')
            ),
            'recent_activities': list(
                LearningActivity.objects.filter(user=student)
                .select_related('course')
                .order_by('-timestamp')[:10]
                .values('activity_type', 'course__title', 'duration', 'timestamp')
            ),
            'assignment_performance': {
                'total_submitted': submissions.filter(status__in=['submitted', 'graded']).count(),
                'total_graded': submissions.filter(status='graded').count(),
                'average_score': submissions.filter(status='graded').aggregate(
                    avg=Avg('score')
                )['avg'],
                'on_time_rate': submissions.filter(
                    status__in=['submitted', 'graded']
                ).exclude(
                    status='late'
                ).count() / max(
                    1, submissions.filter(status__in=['submitted', 'graded']).count()
                )
            },
            'exam_performance': {
                'total_taken': exam_sessions.filter(status__in=['submitted', 'graded']).count(),
                'total_passed': exam_sessions.filter(is_passed=True).count(),
                'average_score': exam_sessions.filter(status='graded').aggregate(
                    avg=Avg('score')
                )['avg']
            }
        }
        
        return Response(overview)
    
    @action(detail=True, methods=['get'])
    def study_pattern(self, request, pk=None):
        analytics = self.get_object()
        student = analytics.student
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        records = DailyStudyRecord.objects.filter(
            user=student,
            date__gte=start_date.date()
        )
        
        activities = LearningActivity.objects.filter(
            user=student,
            timestamp__gte=start_date
        )
        
        pattern = {
            'weekly_pattern': analytics.weekly_pattern,
            'peak_times': analytics.peak_study_times,
            'daily_study_hours': list(
                records.values('date')
                .annotate(hours=Sum('total_study_time') / 3600.0)
                .order_by('date')
            ),
            'focus_trend': list(
                records.values('date')
                .annotate(focus=Avg('focus_score'))
                .order_by('date')
            ),
            'activity_distribution': list(
                activities.values('activity_type')
                .annotate(count=Count('id'), duration=Sum('duration'))
                .order_by('-duration')
            )
        }
        
        return Response(pattern)


class TeacherAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = TeacherAnalytics.objects.select_related('teacher').all()
    serializer_class = TeacherAnalyticsSerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrSelf]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            queryset = queryset.filter(teacher=user)
        
        return queryset
    
    @action(detail=True, methods=['get'])
    def teaching_overview(self, request, pk=None):
        analytics = self.get_object()
        teacher = analytics.teacher
        
        courses = Course.objects.filter(teacher=teacher)
        course_ids = courses.values_list('id', flat=True)
        
        enrollments = Enrollment.objects.filter(course__id__in=course_ids)
        assignments = Assignment.objects.filter(course__id__in=course_ids)
        submissions = Submission.objects.filter(assignment__course__id__in=course_ids)
        exams = Exam.objects.filter(course__id__in=course_ids)
        exam_sessions = ExamSession.objects.filter(exam__course__id__in=course_ids)
        
        overview = {
            'analytics': TeacherAnalyticsSerializer(analytics).data,
            'course_stats': {
                'total_courses': courses.count(),
                'active_courses': courses.filter(status='published').count(),
                'total_students': enrollments.count(),
                'active_students': enrollments.filter(status='enrolled').count()
            },
            'assignment_stats': {
                'total_assignments': assignments.count(),
                'total_submissions': submissions.count(),
                'pending_grading': submissions.filter(status__in=['submitted', 'late']).count(),
                'average_turnaround': analytics.average_assignment_turnaround
            },
            'exam_stats': {
                'total_exams': exams.count(),
                'total_sessions': exam_sessions.count(),
                'average_score': exam_sessions.filter(status='graded').aggregate(
                    avg=Avg('score')
                )['avg'],
                'pass_rate': exam_sessions.filter(is_passed=True).count() / max(
                    1, exam_sessions.filter(status='graded').count()
                )
            },
            'engagement_stats': {
                'average_attendance': analytics.average_attendance_rate,
                'average_interaction': analytics.average_interaction_rate,
                'completion_rate': analytics.course_completion_rate
            }
        }
        
        return Response(overview)


class LearningPathViewSet(viewsets.ModelViewSet):
    queryset = LearningPath.objects.select_related('user').all()
    serializer_class = LearningPathSerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrSelf]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user', 'status']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_student:
            queryset = queryset.filter(user=user)
        
        return queryset
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SkillProgressViewSet(viewsets.ModelViewSet):
    queryset = SkillProgress.objects.select_related('user').all()
    serializer_class = SkillProgressSerializer
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrSelf]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['user', 'skill_category', 'level']
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_student:
            queryset = queryset.filter(user=user)
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def overview(self, request):
        user = request.user
        
        skills = SkillProgress.objects.filter(user=user)
        
        overview = {
            'total_skills': skills.count(),
            'by_level': list(
                skills.values('level')
                .annotate(count=Count('id'))
                .order_by('level')
            ),
            'by_category': list(
                skills.values('skill_category')
                .annotate(count=Count('id'), avg_proficiency=Avg('proficiency'))
                .order_by('-count')
            ),
            'top_skills': list(
                skills.order_by('-proficiency')[:5]
                .values('skill_name', 'proficiency', 'level')
            ),
            'improving_skills': list(
                skills.order_by('-updated_at')[:5]
                .values('skill_name', 'proficiency', 'level')
            )
        }
        
        return Response(overview)


class DashboardView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        user = request.user
        
        if user.is_teacher:
            return self.teacher_dashboard(user)
        elif user.is_student:
            return self.student_dashboard(user)
        else:
            return Response({'error': 'Invalid user role'}, status=400)
    
    def teacher_dashboard(self, user):
        courses = Course.objects.filter(teacher=user, status='published')
        course_ids = courses.values_list('id', flat=True)
        
        enrollments = Enrollment.objects.filter(course__id__in=course_ids)
        submissions = Submission.objects.filter(
            assignment__course__id__in=course_ids,
            status__in=['submitted', 'late']
        )
        
        dashboard_data = {
            'welcome': f'欢迎回来，{user.first_name}老师',
            'stats': {
                'active_courses': courses.count(),
                'total_students': enrollments.count(),
                'pending_grading': submissions.count(),
                'live_sessions_today': 0
            },
            'recent_courses': list(
                courses.order_by('-updated_at')[:5]
                .values('id', 'title', 'students_count', 'total_lessons', 'status')
            ),
            'recent_submissions': list(
                submissions.select_related('student', 'assignment')
                .order_by('-submitted_at')[:10]
                .values(
                    'student__email', 'assignment__title', 'status',
                    'submitted_at', 'score'
                )
            ),
            'upcoming_classes': []
        }
        
        return Response(dashboard_data)
    
    def student_dashboard(self, user):
        enrollments = Enrollment.objects.filter(student=user, status='enrolled')
        course_ids = enrollments.values_list('course_id', flat=True)
        
        assignments = Assignment.objects.filter(
            course__id__in=course_ids,
            status='published'
        )
        
        submissions = Submission.objects.filter(student=user)
        
        dashboard_data = {
            'welcome': f'欢迎回来，{user.first_name}同学',
            'stats': {
                'courses_in_progress': enrollments.count(),
                'assignments_due': assignments.filter(
                    due_date__gte=timezone.now()
                ).count(),
                'exams_upcoming': 0,
                'streak_days': 0
            },
            'current_courses': list(
                enrollments.select_related('course')
                .order_by('-last_active_date')
                .values(
                    'course__id', 'course__title', 'course__teacher__first_name',
                    'course__teacher__last_name', 'progress', 'completed_lessons',
                    'course__total_lessons'
                )
            ),
            'upcoming_assignments': list(
                assignments.filter(due_date__gte=timezone.now())
                .order_by('due_date')[:5]
                .values(
                    'id', 'title', 'course__title', 'due_date', 'total_score'
                )
            ),
            'recent_grades': list(
                submissions.filter(status='graded')
                .select_related('assignment')
                .order_by('-graded_at')[:5]
                .values(
                    'assignment__title', 'score', 'max_score',
                    'percentage', 'is_passed', 'graded_at'
                )
            ),
            'study_suggestions': []
        }
        
        try:
            analytics = StudentAnalytics.objects.get(student=user)
            dashboard_data['stats']['streak_days'] = analytics.streak_days
            dashboard_data['learning_style'] = analytics.learning_style
            dashboard_data['recommendations'] = analytics.recommendations
        except StudentAnalytics.DoesNotExist:
            pass
        
        return Response(dashboard_data)
