from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    AssignmentViewSet,
    AssignmentQuestionViewSet,
    SubmissionViewSet,
    SubmissionCommentViewSet,
    PeerReviewViewSet
)

router = DefaultRouter()
router.register(r'', AssignmentViewSet, basename='assignment')
router.register(r'(?P<assignment_pk>[^/.]+)/questions', AssignmentQuestionViewSet, basename='assignment-question')
router.register(r'(?P<assignment_pk>[^/.]+)/submissions', SubmissionViewSet, basename='assignment-submission')
router.register(r'submissions', SubmissionViewSet, basename='submission')
router.register(r'submissions/(?P<submission_pk>[^/.]+)/comments', SubmissionCommentViewSet, basename='submission-comment')
router.register(r'peer-reviews', PeerReviewViewSet, basename='peer-review')

urlpatterns = [
    path('', include(router.urls)),
]
