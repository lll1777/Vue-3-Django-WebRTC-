from rest_framework import generics, permissions, status, viewsets
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.decorators import action
from django.shortcuts import get_object_or_404
from django.db import transaction
from django.utils import timezone
from django.db.models import Count, Avg
from django_filters.rest_framework import DjangoFilterBackend
import secrets
from .models import (
    Exam, ExamQuestion, ExamSession, MonitoringEvent,
    ProctoringSession, ExamAnswer
)
from .serializers import (
    ExamSerializer, ExamCreateSerializer, ExamDetailSerializer,
    ExamQuestionSerializer, ExamQuestionForStudentSerializer,
    ExamSessionSerializer, ExamSessionForGradingSerializer,
    MonitoringEventSerializer, ProctoringSessionSerializer,
    ExamAnswerSerializer
)


class IsTeacherOrEnrolledStudent(permissions.BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated

    def has_object_permission(self, request, view, obj):
        if request.user.is_teacher:
            return True
        
        if isinstance(obj, Exam):
            from courses.models import Enrollment
            return Enrollment.objects.filter(
                student=request.user,
                course=obj.course
            ).exists()
        
        if isinstance(obj, ExamSession):
            return obj.student == request.user
        
        return False


class ExamViewSet(viewsets.ModelViewSet):
    queryset = Exam.objects.select_related('course', 'teacher').all()
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrEnrolledStudent]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'exam_type', 'course', 'teacher']
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ExamCreateSerializer
        elif self.action == 'retrieve':
            return ExamDetailSerializer
        return ExamSerializer
    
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
                status__in=['scheduled', 'active', 'completed', 'graded']
            )
        return queryset.none()
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def publish(self, request, pk=None):
        exam = self.get_object()
        
        if request.user != exam.teacher:
            return Response(
                {'error': '只有创建教师可以发布考试'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        exam.status = Exam.Status.SCHEDULED
        exam.published_at = timezone.now()
        exam.save()
        
        return Response(ExamDetailSerializer(exam).data)
    
    @action(detail=True, methods=['post'], permission_classes=[permissions.IsAuthenticated])
    def activate(self, request, pk=None):
        exam = self.get_object()
        
        if request.user != exam.teacher:
            return Response(
                {'error': '只有创建教师可以激活考试'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        exam.status = Exam.Status.ACTIVE
        exam.save()
        
        return Response(ExamDetailSerializer(exam).data)
    
    @action(detail=True, methods=['get'], permission_classes=[permissions.IsAuthenticated])
    def stats(self, request, pk=None):
        exam = self.get_object()
        
        if not request.user.is_teacher:
            return Response(
                {'error': '只有教师可以查看统计'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        sessions = ExamSession.objects.filter(exam=exam)
        
        stats = {
            'total_sessions': sessions.count(),
            'started_count': sessions.filter(status__in=['in_progress', 'paused']).count(),
            'completed_count': sessions.filter(status__in=['completed', 'submitted']).count(),
            'graded_count': sessions.filter(status='graded').count(),
        }
        
        graded_sessions = sessions.filter(status='graded')
        if graded_sessions.exists():
            avg_score = graded_sessions.aggregate(avg=Avg('score'))['avg']
            stats['average_score'] = round(avg_score, 2) if avg_score else None
            
            pass_count = graded_sessions.filter(is_passed=True).count()
            stats['pass_rate'] = round((pass_count / graded_sessions.count()) * 100, 2)
        else:
            stats['average_score'] = None
            stats['pass_rate'] = None
        
        return Response(stats)


class ExamQuestionViewSet(viewsets.ModelViewSet):
    queryset = ExamQuestion.objects.select_related('exam').all()
    serializer_class = ExamQuestionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_serializer_class(self):
        if self.request.user.is_teacher:
            return ExamQuestionSerializer
        return ExamQuestionForStudentSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        exam_id = self.kwargs.get('exam_pk')
        if exam_id:
            queryset = queryset.filter(exam_id=exam_id)
        return queryset
    
    def perform_create(self, serializer):
        exam_id = self.kwargs.get('exam_pk')
        exam = get_object_or_404(Exam, id=exam_id)
        serializer.save(exam=exam)


class ExamSessionViewSet(viewsets.ModelViewSet):
    queryset = ExamSession.objects.select_related(
        'exam', 'student', 'graded_by'
    ).all()
    permission_classes = [permissions.IsAuthenticated, IsTeacherOrEnrolledStudent]
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ['status', 'exam', 'student']
    
    def get_serializer_class(self):
        if self.action in ['update', 'partial_update'] and self.request.user.is_teacher:
            return ExamSessionForGradingSerializer
        return ExamSessionSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            exam_id = self.kwargs.get('exam_pk')
            if exam_id:
                queryset = queryset.filter(exam_id=exam_id)
            return queryset
        elif user.is_student:
            return queryset.filter(student=user)
        return queryset.none()
    
    @action(detail=False, methods=['post'])
    def start(self, request):
        exam_id = request.data.get('exam')
        exam = get_object_or_404(Exam, id=exam_id)
        
        now = timezone.now()
        
        if exam.require_password:
            password = request.data.get('password', '')
            if password != exam.password:
                return Response(
                    {'error': '密码错误'},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        if not exam.allow_late_entry and now > exam.scheduled_end:
            return Response(
                {'error': '考试已结束，不允许入场'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if exam.allow_late_entry:
            late_minutes = (now - exam.scheduled_start).total_seconds() / 60
            if late_minutes > exam.late_entry_threshold:
                return Response(
                    {'error': f'迟到超过{exam.late_entry_threshold}分钟，不允许入场'},
                    status=status.HTTP_403_FORBIDDEN
                )
        
        session, created = ExamSession.objects.get_or_create(
            exam=exam,
            student=request.user,
            defaults={
                'max_score': exam.total_score,
                'status': ExamSession.Status.NOT_STARTED,
                'session_token': secrets.token_urlsafe(32)
            }
        )
        
        if session.status in [ExamSession.Status.COMPLETED, ExamSession.Status.SUBMITTED]:
            return Response(
                {'error': '考试已提交，不能重新开始'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.status = ExamSession.Status.IN_PROGRESS
        session.start_time = now
        session.ip_address = request.META.get('REMOTE_ADDR', '')
        session.user_agent = request.META.get('HTTP_USER_AGENT', '')
        session.save()
        
        ProctoringSession.objects.get_or_create(
            exam_session=session,
            defaults={
                'is_ai_proctoring': exam.face_detection_enabled or exam.object_detection_enabled or exam.audio_monitoring_enabled
            }
        )
        
        MonitoringEvent.objects.create(
            session=session,
            event_type=MonitoringEvent.Type.SESSION_START,
            severity=MonitoringEvent.Severity.LOW,
            title='考试开始',
            description=f'考生{request.user.email}开始考试'
        )
        
        return Response(ExamSessionSerializer(session).data)
    
    @action(detail=True, methods=['post'])
    def pause(self, request, pk=None):
        session = self.get_object()
        
        if session.student != request.user:
            return Response(
                {'error': '只能暂停自己的考试'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if not session.exam.allow_pause:
            return Response(
                {'error': '该考试不允许暂停'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if session.pause_count >= session.exam.max_pauses:
            return Response(
                {'error': '已达到最大暂停次数'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.status = ExamSession.Status.PAUSED
        session.pause_count += 1
        session.save()
        
        MonitoringEvent.objects.create(
            session=session,
            event_type=MonitoringEvent.Type.PAUSE_START,
            severity=MonitoringEvent.Severity.LOW,
            title='暂停考试',
            description=f'考生第{session.pause_count}次暂停考试'
        )
        
        return Response(ExamSessionSerializer(session).data)
    
    @action(detail=True, methods=['post'])
    def resume(self, request, pk=None):
        session = self.get_object()
        
        if session.student != request.user:
            return Response(
                {'error': '只能继续自己的考试'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if session.status != ExamSession.Status.PAUSED:
            return Response(
                {'error': '考试未处于暂停状态'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.status = ExamSession.Status.IN_PROGRESS
        session.save()
        
        MonitoringEvent.objects.create(
            session=session,
            event_type=MonitoringEvent.Type.PAUSE_END,
            severity=MonitoringEvent.Severity.LOW,
            title='继续考试',
            description='考生继续考试'
        )
        
        return Response(ExamSessionSerializer(session).data)
    
    @action(detail=True, methods=['post'])
    def submit(self, request, pk=None):
        session = self.get_object()
        
        if session.student != request.user:
            return Response(
                {'error': '只能提交自己的考试'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        if session.status in [ExamSession.Status.SUBMITTED, ExamSession.Status.COMPLETED]:
            return Response(
                {'error': '考试已提交'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        session.answers = request.data.get('answers', session.answers)
        session.end_time = timezone.now()
        
        if session.start_time:
            session.actual_duration = int((session.end_time - session.start_time).total_seconds())
        
        auto_graded = self.auto_grade(session)
        
        session.status = ExamSession.Status.SUBMITTED
        session.save()
        
        MonitoringEvent.objects.create(
            session=session,
            event_type=MonitoringEvent.Type.SESSION_END,
            severity=MonitoringEvent.Severity.LOW,
            title='考试提交',
            description=f'考生提交考试，自动批改结果: {"成功" if auto_graded else "需要人工批改"}'
        )
        
        return Response(ExamSessionSerializer(session).data)
    
    def auto_grade(self, session):
        exam = session.exam
        questions = exam.questions.all()
        
        total_score = 0.0
        needs_manual = False
        grading_details = {}
        
        for question in questions:
            q_id = str(question.id)
            student_answer = session.answers.get(q_id)
            
            if question.question_type in [
                ExamQuestion.Type.MULTIPLE_CHOICE,
                ExamQuestion.Type.MULTIPLE_SELECT,
                ExamQuestion.Type.TRUE_FALSE,
                ExamQuestion.Type.FILL_BLANK,
                ExamQuestion.Type.NUMERIC,
                ExamQuestion.Type.MATCHING,
                ExamQuestion.Type.ORDERING
            ]:
                correct = self.check_auto_answer(question, student_answer)
                if correct:
                    total_score += question.score
                    grading_details[q_id] = {
                        'score': question.score,
                        'max_score': question.score,
                        'correct': True,
                        'auto_graded': True
                    }
                else:
                    grading_details[q_id] = {
                        'score': 0,
                        'max_score': question.score,
                        'correct': False,
                        'auto_graded': True
                    }
            else:
                needs_manual = True
                grading_details[q_id] = {
                    'score': None,
                    'max_score': question.score,
                    'needs_grading': True,
                    'auto_graded': False
                }
            
            ExamAnswer.objects.create(
                session=session,
                question=question,
                answer=student_answer if student_answer else {},
                is_blank=student_answer is None or student_answer == ''
            )
        
        if not needs_manual:
            session.score = total_score
            session.percentage = (total_score / session.max_score) * 100 if session.max_score > 0 else 0
            session.is_passed = session.percentage >= exam.passing_score
            session.status = ExamSession.Status.GRADED
            session.graded_at = timezone.now()
        
        session.save()
        return not needs_manual
    
    @staticmethod
    def check_auto_answer(question, student_answer):
        if student_answer is None:
            return False
        
        correct_answer = question.correct_answer
        
        if question.question_type == ExamQuestion.Type.MULTIPLE_CHOICE:
            return str(student_answer) == str(correct_answer.get('answer', ''))
        
        elif question.question_type == ExamQuestion.Type.MULTIPLE_SELECT:
            student_set = set(str(a) for a in student_answer) if isinstance(student_answer, list) else set()
            correct_set = set(str(a) for a in correct_answer.get('answers', []))
            return student_set == correct_set
        
        elif question.question_type == ExamQuestion.Type.TRUE_FALSE:
            return bool(student_answer) == bool(correct_answer.get('answer', False))
        
        elif question.question_type == ExamQuestion.Type.NUMERIC:
            try:
                student_val = float(student_answer)
                correct_val = float(correct_answer.get('answer', 0))
                tolerance = float(correct_answer.get('tolerance', 0.001))
                return abs(student_val - correct_val) <= tolerance
            except (ValueError, TypeError):
                return False
        
        elif question.question_type == ExamQuestion.Type.FILL_BLANK:
            correct_blanks = correct_answer.get('answers', [])
            if not isinstance(student_answer, list) or len(student_answer) != len(correct_blanks):
                return False
            
            for student_blank, correct_blank in zip(student_answer, correct_blanks):
                if isinstance(correct_blank, list):
                    if str(student_blank).strip().lower() not in [str(c).strip().lower() for c in correct_blank]:
                        return False
                else:
                    if str(student_blank).strip().lower() != str(correct_blank).strip().lower():
                        return False
            return True
        
        elif question.question_type == ExamQuestion.Type.MATCHING:
            student_pairs = student_answer if isinstance(student_answer, dict) else {}
            correct_pairs = correct_answer.get('pairs', {})
            return student_pairs == correct_pairs
        
        elif question.question_type == ExamQuestion.Type.ORDERING:
            student_order = student_answer if isinstance(student_answer, list) else []
            correct_order = correct_answer.get('order', [])
            return student_order == correct_order
        
        return False
    
    @action(detail=True, methods=['post'])
    def grade(self, request, pk=None):
        session = self.get_object()
        
        if not request.user.is_teacher:
            return Response(
                {'error': '只有教师可以批改考试'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        score = request.data.get('score')
        if score is not None:
            session.score = score
            session.percentage = (score / session.max_score) * 100 if session.max_score > 0 else 0
            session.is_passed = session.percentage >= session.exam.passing_score
        
        session.grading_comment = request.data.get('grading_comment', session.grading_comment)
        session.status = ExamSession.Status.GRADED
        session.graded_by = request.user
        session.graded_at = timezone.now()
        
        session.save()
        
        return Response(ExamSessionForGradingSerializer(session).data)


class MonitoringEventViewSet(viewsets.ModelViewSet):
    queryset = MonitoringEvent.objects.select_related(
        'session', 'flagged_by', 'reviewed_by'
    ).all()
    serializer_class = MonitoringEventSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        session_id = self.kwargs.get('session_pk')
        if session_id:
            queryset = queryset.filter(session_id=session_id)
        
        user = self.request.user
        if user.is_student:
            queryset = queryset.filter(session__student=user)
        
        return queryset
    
    @action(detail=False, methods=['post'])
    def report(self, request):
        session_id = request.data.get('session')
        event_type = request.data.get('event_type')
        title = request.data.get('title')
        description = request.data.get('description', '')
        metadata = request.data.get('metadata', {})
        
        try:
            session = ExamSession.objects.get(id=session_id)
        except ExamSession.DoesNotExist:
            return Response(
                {'error': '会话不存在'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        event = MonitoringEvent.objects.create(
            session=session,
            event_type=event_type,
            title=title,
            description=description,
            metadata=metadata
        )
        
        if event_type in [
            MonitoringEvent.Type.VIOLATION,
            MonitoringEvent.Type.CRITICAL_VIOLATION,
            MonitoringEvent.Type.MULTIPLE_FACES,
            MonitoringEvent.Type.FACE_NOT_DETECTED,
            MonitoringEvent.Type.TAB_SWITCH
        ]:
            session.violation_count += 1
            session.save()
            
            if event_type == MonitoringEvent.Type.TAB_SWITCH:
                session.tab_switch_count += 1
                session.save()
                
                if session.tab_switch_count >= session.exam.tab_switch_limit:
                    event.severity = MonitoringEvent.Severity.HIGH
                    event.is_flagged = True
                    event.save()
                    
                    if session.exam.auto_submit_on_violation:
                        session.status = ExamSession.Status.TERMINATED
                        session.auto_submitted = True
                        session.submit_reason = f'切屏次数超过限制({session.tab_switch_count}次)'
                        session.save()
        
        if session.violation_count >= session.exam.violation_threshold:
            event.severity = MonitoringEvent.Severity.CRITICAL
            event.is_flagged = True
            event.save()
            
            if session.exam.auto_submit_on_violation:
                session.status = ExamSession.Status.TERMINATED
                session.auto_submitted = True
                session.submit_reason = f'违规次数超过阈值({session.violation_count}次)'
                session.save()
        
        return Response(MonitoringEventSerializer(event).data)


class ProctoringSessionViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = ProctoringSession.objects.select_related(
        'exam_session', 'proctor'
    ).all()
    serializer_class = ProctoringSessionSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        
        if user.is_teacher:
            return queryset
        elif user.is_student:
            return queryset.filter(exam_session__student=user)
        return queryset.none()
