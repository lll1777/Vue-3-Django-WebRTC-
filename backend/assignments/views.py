from rest_framework import generics, permissions, status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils import timezone
from django.db.models import Count, Avg
from django_filters.rest_framework import DjangoFilterBackend
from .models import (
    Assignment, AssignmentQuestion, Submission, 
    SubmissionComment, PeerReview
)
from .serializers import (
    AssignmentSerializer, AssignmentCreateSerializer, AssignmentDetailSerializer,
    AssignmentQuestionSerializer, SubmissionSerializer, 
    SubmissionForGradingSerializer, SubmissionCommentSerializer, PeerReviewSerializer
)


class IsTeacherOrEnrolledStudent(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.user.is_teacher:
            return True
        
        if isinstance(obj, Assignment):
            from courses.models import Enrollment
            return Enrollment.objects.filter(
                student=request.user,
                course=obj.course
            ).exists()
        
        if isinstance(obj, Submission):
            return obj.student == request.user
        
        return False


class AssignmentViewSet(viewsets.ModelViewSet):
    queryset = Assignment.objects.select_related('course', 'teacher', 'lesson').all()
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrEnrolledStudent]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'assignment_type', 'course', 'lesson', 'teacher']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return AssignmentCreateSerializer
        elif self.action == 'retrieve':
            return AssignmentDetailSerializer
        return AssignmentSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            return queryset
        elif user.is_student:
            from courses.models import Enrollment
            enrolled_course_ids = Enrollment.objects.filter(
                student=user
            ).values_list('course_id', flat=True)
            return queryset.filter(
                course_id__in=enrolled_course_ids,
                status__in=['published', 'closed']
            )
        return queryset.none()
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def publish(self, request, pk=None):
        assignment = self.get_object()
        
        if request.user != assignment.teacher:
            return Response(
                {'error': '只有创建教师可以发布作业'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        assignment.status = Assignment.Status.PUBLISHED
        assignment.published_at = timezone.now()
        assignment.save()
        
        return Response(AssignmentDetailSerializer(assignment).data)
    
    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def stats(self, request, pk=None):
        assignment = self.get_object()
        
        if request.user != assignment.teacher and not request.user.is_teacher:
            return Response(
                {'error': '只有教师可以查看统计'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        submissions = Submission.objects.filter(assignment=assignment)
        
        stats = {
            'total_submissions': submissions.count(),
            'graded_count': submissions.filter(status='graded').count(),
            'pending_count': submissions.filter(status__in=['submitted', 'late']).count(),
            'draft_count': submissions.filter(status='draft').count(),
        }
        
        graded_submissions = submissions.filter(status='graded')
        if graded_submissions.exists():
            avg_score = graded_submissions.aggregate(avg=Avg('score'))['avg']
            stats['average_score'] = round(avg_score, 2) if avg_score else None
            
            pass_count = graded_submissions.filter(is_passed=True).count()
            stats['pass_rate'] = round((pass_count / graded_submissions.count()) * 100, 2)
        else:
            stats['average_score'] = None
            stats['pass_rate'] = None
        
        return Response(stats)


class AssignmentQuestionViewSet(viewsets.ModelViewSet):
    queryset = AssignmentQuestion.objects.select_related('assignment').all()
    serializer_class = AssignmentQuestionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        assignment_id = self.kwargs.get('assignment_pk')
        if assignment_id:
            queryset = queryset.filter(assignment_id=assignment_id)
        return queryset
    
    def perform_create(self, serializer):
        assignment_id = self.kwargs.get('assignment_pk')
        assignment = get_object_or_404(Assignment, id=assignment_id)
        serializer.save(assignment=assignment)


class SubmissionViewSet(viewsets.ModelViewSet):
    queryset = Submission.objects.select_related(
        'assignment', 'student', 'grader'
    ).all()
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrEnrolledStudent]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'assignment', 'student']
    
    def get_serializer_class(self):
        if self.action in ['update', 'partial_update'] and self.request.user.is_teacher:
            return SubmissionForGradingSerializer
        return SubmissionSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            assignment_id = self.kwargs.get('assignment_pk')
            if assignment_id:
                queryset = queryset.filter(assignment_id=assignment_id)
            return queryset
        elif user.is_student:
            return queryset.filter(student=user)
        return queryset.none()
    
    @action(detail=False, methods=['post'])
    def start(self, request):
        assignment_id = request.data.get('assignment')
        assignment = get_object_or_404(Assignment, id=assignment_id)
        
        submission, created = Submission.objects.get_or_create(
            assignment=assignment,
            student=request.user,
            defaults={
                'max_score': assignment.total_score,
                'status': Submission.Status.DRAFT
            }
        )
        
        return Response(SubmissionSerializer(submission).data)
    
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        submission = self.get_object()
        
        if submission.student != request.user:
            return Response(
                {'error': '只能提交自己的作业'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if submission.status in [Submission.Status.SUBMITTED, Submission.Status.LATE]:
            return Response(
                {'error': '作业已提交'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        submission.answers = request.data.get('answers', submission.answers)
        submission.attachments = request.data.get('attachments', submission.attachments)
        submission.comment = request.data.get('comment', submission.comment)
        submission.submitted_at = timezone.now()
        
        if submission.assignment.due_date and submission.submitted_at > submission.assignment.due_date:
            submission.status = Submission.Status.LATE
        else:
            submission.status = Submission.Status.SUBMITTED
        
        auto_graded = submission.calculate_score()
        if auto_graded:
            submission.status = Submission.Status.GRADED
            submission.graded_at = timezone.now()
        
        submission.save()
        
        return Response(SubmissionSerializer(submission).data)
    
    @action(detail=True, methods=['post'])
    def grade(self, request, pk=None):
        submission = self.get_object()
        
        if not request.user.is_teacher:
            return Response(
                {'error': '只有教师可以批改作业'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        score = request.data.get('score')
        if score is not None:
            submission.score = score
            submission.percentage = (score / submission.max_score) * 100 if submission.max_score > 0 else 0
            submission.is_passed = submission.percentage >= submission.assignment.passing_score
        
        submission.grading_comment = request.data.get('grading_comment', submission.grading_comment)
        submission.grading_details = request.data.get('grading_details', submission.grading_details)
        submission.status = Submission.Status.GRADED
        submission.grader = request.user
        submission.graded_at = timezone.now()
        
        submission.save()
        
        return Response(SubmissionForGradingSerializer(submission).data)
    
    @action(detail=True, methods=['post'])
    def return_submission(self, request, pk=None):
        submission = self.get_object()
        
        if not request.user.is_teacher:
            return Response(
                {'error': '只有教师可以退回作业'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if submission.submission_count >= submission.assignment.max_resubmissions:
            return Response(
                {'error': '已达到最大提交次数'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        submission.status = Submission.Status.RETURNED
        submission.returned_at = timezone.now()
        submission.grading_comment = request.data.get('grading_comment', submission.grading_comment)
        submission.save()
        
        return Response(SubmissionSerializer(submission).data)


class SubmissionCommentViewSet(viewsets.ModelViewSet):
    serializer_class = SubmissionCommentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        submission_id = self.kwargs.get('submission_pk')
        return SubmissionComment.objects.filter(
            submission_id=submission_id,
            parent=None
        ).select_related('author', 'question')
    
    def perform_create(self, serializer):
        submission_id = self.kwargs.get('submission_pk')
        submission = get_object_or_404(Submission, id=submission_id)
        serializer.save(submission=submission, author=self.request.user)


class PeerReviewViewSet(viewsets.ModelViewSet):
    queryset = PeerReview.objects.select_related(
        'submission', 'reviewer', 'appeal_resolved_by'
    ).all()
    serializer_class = PeerReviewSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            return queryset
        elif user.is_student:
            return queryset.filter(reviewer=user)
        return queryset.none()
    
    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        review = self.get_object()
        
        if review.reviewer != request.user:
            return Response(
                {'error': '只能开始自己的评审'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        review.status = PeerReview.Status.IN_PROGRESS
        review.started_at = timezone.now()
        review.save()
        
        return Response(PeerReviewSerializer(review).data)
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        review = self.get_object()
        
        if review.reviewer != request.user:
            return Response(
                {'error': '只能完成自己的评审'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        review.scores = request.data.get('scores', review.scores)
        review.comment = request.data.get('comment', review.comment)
        review.suggestions = request.data.get('suggestions', review.suggestions)
        
        if review.scores:
            review.total_score = sum(review.scores.values())
        
        review.status = PeerReview.Status.COMPLETED
        review.completed_at = timezone.now()
        review.save()
        
        return Response(PeerReviewSerializer(review).data)
    
    @action(detail=True, methods=['post'])
    def appeal(self, request, pk=None):
        review = self.get_object()
        
        if review.submission.student != request.user:
            return Response(
                {'error': '只能对自己的作业评审提出申诉'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        review.appeal_comment = request.data.get('appeal_comment', '')
        review.status = PeerReview.Status.APPEALED
        review.save()
        
        return Response(PeerReviewSerializer(review).data)
