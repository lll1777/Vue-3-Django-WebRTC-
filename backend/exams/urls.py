from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ExamViewSet,
    ExamQuestionViewSet,
    ExamSessionViewSet,
    MonitoringEventViewSet,
    ProctoringSessionViewSet
)

router = DefaultRouter()
router.register(r'', ExamViewSet, basename='exam')
router.register(r'(?P<exam_pk>[^/.]+)/questions', ExamQuestionViewSet, basename='exam-question')
router.register(r'(?P<exam_pk>[^/.]+)/sessions', ExamSessionViewSet, basename='exam-session')
router.register(r'sessions', ExamSessionViewSet, basename='session')
router.register(r'sessions/(?P<session_pk>[^/.]+)/events', MonitoringEventViewSet, basename='monitoring-event')
router.register(r'events', MonitoringEventViewSet, basename='event')
router.register(r'proctoring', ProctoringSessionViewSet, basename='proctoring')

urlpatterns = [
    path('', include(router.urls)),
]
