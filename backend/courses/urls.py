from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CourseCategoryViewSet,
    CourseViewSet,
    LessonViewSet,
    EnrollmentViewSet
)

router = DefaultRouter()
router.register(r'categories', CourseCategoryViewSet, basename='category')
router.register(r'', CourseViewSet, basename='course')
router.register(r'(?P<course_pk>[^/.]+)/lessons', LessonViewSet, basename='lesson')
router.register(r'enrollments', EnrollmentViewSet, basename='enrollment')

urlpatterns = [
    path('', include(router.urls)),
]
