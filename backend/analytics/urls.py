from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    LearningActivityViewSet,
    DailyStudyRecordViewSet,
    CourseAnalyticsViewSet,
    StudentAnalyticsViewSet,
    TeacherAnalyticsViewSet,
    LearningPathViewSet,
    SkillProgressViewSet,
    DashboardView
)

router = DefaultRouter()
router.register(r'activities', LearningActivityViewSet, basename='learning-activity')
router.register(r'daily-records', DailyStudyRecordViewSet, basename='daily-study-record')
router.register(r'course', CourseAnalyticsViewSet, basename='course-analytics')
router.register(r'student', StudentAnalyticsViewSet, basename='student-analytics')
router.register(r'teacher', TeacherAnalyticsViewSet, basename='teacher-analytics')
router.register(r'learning-paths', LearningPathViewSet, basename='learning-path')
router.register(r'skills', SkillProgressViewSet, basename='skill-progress')

urlpatterns = [
    path('', include(router.urls)),
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
]
