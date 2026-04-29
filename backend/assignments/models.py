from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import uuid


class Assignment(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        PUBLISHED = 'published', _('已发布')
        CLOSED = 'closed', _('已截止')
        ARCHIVED = 'archived', _('已归档')

    class Type(models.TextChoices):
        HOMEWORK = 'homework', _('课后作业')
        QUIZ = 'quiz', _('小测验')
        PROJECT = 'project', _('项目作业')
        ESSAY = 'essay', _('论文作业')
        PRACTICE = 'practice', _('练习作业')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(_('作业标题'), max_length=200)
    description = models.TextField(_('作业描述'))
    
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='assignments',
        verbose_name=_('所属课程')
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='assignments',
        verbose_name=_('关联课节')
    )
    
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_assignments',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_('创建教师')
    )
    
    assignment_type = models.CharField(
        _('作业类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.HOMEWORK
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    total_score = models.FloatField(_('总分'), default=100.0)
    passing_score = models.FloatField(_('及格分'), default=60.0)
    
    due_date = models.DateTimeField(_('截止日期'))
    late_submission_allowed = models.BooleanField(_('允许迟交'), default=True)
    late_penalty_percent = models.FloatField(_('迟交扣分比例(%)'), default=10.0)
    
    allow_resubmission = models.BooleanField(_('允许重新提交'), default=True)
    max_resubmissions = models.IntegerField(_('最大提交次数'), default=3)
    
    is_peer_review = models.BooleanField(_('是否互评作业'), default=False)
    
    attachments = models.JSONField(_('附件列表'), default=list, blank=True)
    
    tags = models.JSONField(_('标签'), default=list, blank=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    published_at = models.DateTimeField(_('发布时间'), blank=True, null=True)

    class Meta:
        verbose_name = _('作业')
        verbose_name_plural = _('作业')
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class AssignmentQuestion(models.Model):
    class Type(models.TextChoices):
        MULTIPLE_CHOICE = 'multiple_choice', _('单选题')
        MULTIPLE_SELECT = 'multiple_select', _('多选题')
        TRUE_FALSE = 'true_false', _('判断题')
        SHORT_ANSWER = 'short_answer', _('简答题')
        ESSAY = 'essay', _('论述题')
        FILL_BLANK = 'fill_blank', _('填空题')
        CODE = 'code', _('编程题')
        FILE_UPLOAD = 'file_upload', _('文件上传题')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='questions',
        verbose_name=_('所属作业')
    )
    
    question_type = models.CharField(
        _('题目类型'),
        max_length=20,
        choices=Type.choices
    )
    
    order = models.IntegerField(_('排序'), default=0)
    content = models.TextField(_('题目内容'))
    explanation = models.TextField(_('答案解析'), blank=True, null=True)
    
    options = models.JSONField(_('选项'), default=list, blank=True)
    correct_answer = models.JSONField(_('正确答案'), default=dict, blank=True)
    
    score = models.FloatField(_('分值'), default=10.0)
    difficulty = models.IntegerField(_('难度系数(1-5)'), default=3)
    
    is_required = models.BooleanField(_('是否必做'), default=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('作业题目')
        verbose_name_plural = _('作业题目')
        ordering = ['order', 'created_at']

    def __str__(self):
        return f'{self.get_question_type_display()} - {self.content[:50]}'


class Submission(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        SUBMITTED = 'submitted', _('已提交')
        LATE = 'late', _('迟交')
        GRADED = 'graded', _('已批改')
        RETURNED = 'returned', _('已退回')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assignment = models.ForeignKey(
        Assignment,
        on_delete=models.CASCADE,
        related_name='submissions',
        verbose_name=_('所属作业')
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submissions',
        limit_choices_to={'role': 'student'},
        verbose_name=_('提交学生')
    )
    
    status = models.CharField(
        _('提交状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    submission_count = models.IntegerField(_('提交次数'), default=1)
    
    answers = models.JSONField(_('答案内容'), default=dict, blank=True)
    attachments = models.JSONField(_('附件列表'), default=list, blank=True)
    comment = models.TextField(_('学生备注'), blank=True, null=True)
    
    score = models.FloatField(_('得分'), blank=True, null=True)
    max_score = models.FloatField(_('满分'), default=100.0)
    percentage = models.FloatField(_('百分比'), blank=True, null=True)
    is_passed = models.BooleanField(_('是否及格'), blank=True, null=True)
    
    grader = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='graded_submissions',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_('批改教师')
    )
    grading_comment = models.TextField(_('批改评语'), blank=True, null=True)
    grading_details = models.JSONField(_('评分详情'), default=dict, blank=True)
    
    peer_reviewers = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='peer_reviews',
        blank=True,
        verbose_name=_('互评者')
    )
    
    submitted_at = models.DateTimeField(_('提交时间'), blank=True, null=True)
    graded_at = models.DateTimeField(_('批改时间'), blank=True, null=True)
    returned_at = models.DateTimeField(_('退回时间'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('作业提交')
        verbose_name_plural = _('作业提交')
        unique_together = ['assignment', 'student']
        ordering = ['-submitted_at']

    def __str__(self):
        return f'{self.student.email} - {self.assignment.title}'

    def calculate_score(self):
        if not self.answers:
            return None
        
        total_score = 0.0
        auto_graded = True
        
        questions = self.assignment.questions.all()
        grading_details = {}
        
        for question in questions:
            q_id = str(question.id)
            student_answer = self.answers.get(q_id)
            
            if question.question_type in [
                AssignmentQuestion.Type.MULTIPLE_CHOICE,
                AssignmentQuestion.Type.MULTIPLE_SELECT,
                AssignmentQuestion.Type.TRUE_FALSE,
                AssignmentQuestion.Type.FILL_BLANK
            ]:
                correct = self.check_auto_answer(question, student_answer)
                if correct:
                    total_score += question.score
                    grading_details[q_id] = {'score': question.score, 'max_score': question.score, 'correct': True}
                else:
                    grading_details[q_id] = {'score': 0, 'max_score': question.score, 'correct': False}
            else:
                auto_graded = False
                grading_details[q_id] = {'score': None, 'max_score': question.score, 'needs_grading': True}
        
        self.score = total_score if auto_graded else None
        self.percentage = (total_score / self.max_score) * 100 if auto_graded and self.max_score > 0 else None
        self.is_passed = self.percentage >= self.assignment.passing_score if self.percentage is not None else None
        self.grading_details = grading_details
        
        return auto_graded

    @staticmethod
    def check_auto_answer(question, student_answer):
        if student_answer is None:
            return False
        
        correct_answer = question.correct_answer
        
        if question.question_type == AssignmentQuestion.Type.MULTIPLE_CHOICE:
            return str(student_answer) == str(correct_answer.get('answer', ''))
        
        elif question.question_type == AssignmentQuestion.Type.MULTIPLE_SELECT:
            student_set = set(str(a) for a in student_answer) if isinstance(student_answer, list) else set()
            correct_set = set(str(a) for a in correct_answer.get('answers', []))
            return student_set == correct_set
        
        elif question.question_type == AssignmentQuestion.Type.TRUE_FALSE:
            return bool(student_answer) == bool(correct_answer.get('answer', False))
        
        elif question.question_type == AssignmentQuestion.Type.FILL_BLANK:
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
        
        return False


class SubmissionComment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name=_('所属提交')
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='submission_comments',
        verbose_name=_('作者')
    )
    
    question = models.ForeignKey(
        AssignmentQuestion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='comments',
        verbose_name=_('关联题目')
    )
    
    content = models.TextField(_('评论内容'))
    attachments = models.JSONField(_('附件'), default=list, blank=True)
    
    is_private = models.BooleanField(_('是否私密'), default=False)
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='replies',
        verbose_name=_('父评论')
    )
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('提交评论')
        verbose_name_plural = _('提交评论')
        ordering = ['created_at']

    def __str__(self):
        return f'{self.author.email} - {self.content[:50]}'


class PeerReview(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', _('待评审')
        IN_PROGRESS = 'in_progress', _('评审中')
        COMPLETED = 'completed', _('已完成')
        APPEALED = 'appealed', _('已申诉')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    submission = models.ForeignKey(
        Submission,
        on_delete=models.CASCADE,
        related_name='peer_reviews',
        verbose_name=_('所属提交')
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='given_peer_reviews',
        verbose_name=_('评审者')
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING
    )
    
    scores = models.JSONField(_('各项评分'), default=dict, blank=True)
    total_score = models.FloatField(_('总分'), blank=True, null=True)
    
    comment = models.TextField(_('评语'), blank=True, null=True)
    suggestions = models.TextField(_('建议'), blank=True, null=True)
    
    appeal_comment = models.TextField(_('申诉内容'), blank=True, null=True)
    appeal_resolved = models.BooleanField(_('申诉已解决'), default=False)
    appeal_resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_appeals',
        verbose_name=_('申诉解决人')
    )
    
    started_at = models.DateTimeField(_('开始时间'), blank=True, null=True)
    completed_at = models.DateTimeField(_('完成时间'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('互评')
        verbose_name_plural = _('互评')
        unique_together = ['submission', 'reviewer']

    def __str__(self):
        return f'{self.reviewer.email} 评审 {self.submission}'
