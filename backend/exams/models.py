from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import uuid


class Exam(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        SCHEDULED = 'scheduled', _('已安排')
        ACTIVE = 'active', _('进行中')
        COMPLETED = 'completed', _('已完成')
        GRADING = 'grading', _('批改中')
        GRADED = 'graded', _('已批改')
        ARCHIVED = 'archived', _('已归档')

    class Type(models.TextChoices):
        QUIZ = 'quiz', _('小测验')
        MIDTERM = 'midterm', _('期中考试')
        FINAL = 'final', _('期末考试')
        PRACTICE = 'practice', _('模拟练习')
        CERTIFICATION = 'certification', _('认证考试')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(_('考试标题'), max_length=200)
    description = models.TextField(_('考试描述'), blank=True, null=True)
    
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='exams',
        verbose_name=_('所属课程')
    )
    
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='created_exams',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_('创建教师')
    )
    
    exam_type = models.CharField(
        _('考试类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.QUIZ
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    total_score = models.FloatField(_('总分'), default=100.0)
    passing_score = models.FloatField(_('及格分'), default=60.0)
    
    duration_minutes = models.IntegerField(_('考试时长(分钟)'), default=60)
    buffer_time_minutes = models.IntegerField(_('缓冲时间(分钟)'), default=5)
    
    scheduled_start = models.DateTimeField(_('预定开始时间'))
    scheduled_end = models.DateTimeField(_('预定结束时间'))
    
    allow_late_entry = models.BooleanField(_('允许迟到入场'), default=True)
    late_entry_threshold = models.IntegerField(_('迟到入场阈值(分钟)'), default=15)
    
    allow_pause = models.BooleanField(_('允许暂停'), default=False)
    max_pauses = models.IntegerField(_('最大暂停次数'), default=0)
    
    shuffle_questions = models.BooleanField(_('题目随机排序'), default=False)
    shuffle_options = models.BooleanField(_('选项随机排序'), default=False)
    
    one_question_at_a_time = models.BooleanField(_('每次显示一题'), default=False)
    allow_going_back = models.BooleanField(_('允许返回修改'), default=True)
    
    show_result_immediately = models.BooleanField(_('立即显示成绩'), default=False)
    show_correct_answers = models.BooleanField(_('显示正确答案'), default=False)
    
    password = models.CharField(_('考试密码'), max_length=100, blank=True, null=True)
    require_password = models.BooleanField(_('需要密码'), default=False)
    
    ip_restriction = models.BooleanField(_('IP限制'), default=False)
    allowed_ips = models.JSONField(_('允许的IP列表'), default=list, blank=True)
    
    webcam_required = models.BooleanField(_('需要摄像头'), default=True)
    microphone_required = models.BooleanField(_('需要麦克风'), default=False)
    screen_share_required = models.BooleanField(_('需要屏幕共享'), default=True)
    
    tab_switch_limit = models.IntegerField(_('切屏限制次数'), default=3)
    tab_switch_penalty = models.IntegerField(_('切屏扣分(每次)'), default=5)
    
    face_detection_enabled = models.BooleanField(_('开启人脸检测'), default=True)
    object_detection_enabled = models.BooleanField(_('开启物体检测'), default=True)
    audio_monitoring_enabled = models.BooleanField(_('开启音频监控'), default=True)
    
    auto_submit_on_violation = models.BooleanField(_('违规自动提交'), default=False)
    violation_threshold = models.IntegerField(_('违规阈值'), default=5)
    
    tags = models.JSONField(_('标签'), default=list, blank=True)
    attachments = models.JSONField(_('附件'), default=list, blank=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)
    published_at = models.DateTimeField(_('发布时间'), blank=True, null=True)

    class Meta:
        verbose_name = _('考试')
        verbose_name_plural = _('考试')
        ordering = ['-scheduled_start']

    def __str__(self):
        return self.title


class ExamQuestion(models.Model):
    class Type(models.TextChoices):
        MULTIPLE_CHOICE = 'multiple_choice', _('单选题')
        MULTIPLE_SELECT = 'multiple_select', _('多选题')
        TRUE_FALSE = 'true_false', _('判断题')
        SHORT_ANSWER = 'short_answer', _('简答题')
        ESSAY = 'essay', _('论述题')
        FILL_BLANK = 'fill_blank', _('填空题')
        MATCHING = 'matching', _('匹配题')
        ORDERING = 'ordering', _('排序题')
        NUMERIC = 'numeric', _('数值题')
        CODE = 'code', _('编程题')

    class Difficulty(models.TextChoices):
        VERY_EASY = 'very_easy', _('非常简单')
        EASY = 'easy', _('简单')
        MEDIUM = 'medium', _('中等')
        HARD = 'hard', _('困难')
        VERY_HARD = 'very_hard', _('非常困难')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='questions',
        verbose_name=_('所属考试')
    )
    
    question_type = models.CharField(
        _('题目类型'),
        max_length=20,
        choices=Type.choices
    )
    
    difficulty = models.CharField(
        _('难度'),
        max_length=20,
        choices=Difficulty.choices,
        default=Difficulty.MEDIUM
    )
    
    order = models.IntegerField(_('排序'), default=0)
    content = models.TextField(_('题目内容'))
    explanation = models.TextField(_('答案解析'), blank=True, null=True)
    
    options = models.JSONField(_('选项'), default=list, blank=True)
    correct_answer = models.JSONField(_('正确答案'), default=dict, blank=True)
    
    score = models.FloatField(_('分值'), default=10.0)
    partial_score = models.BooleanField(_('允许部分得分'), default=False)
    
    is_required = models.BooleanField(_('是否必做'), default=True)
    
    tags = models.JSONField(_('标签'), default=list, blank=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('考试题目')
        verbose_name_plural = _('考试题目')
        ordering = ['order', 'created_at']

    def __str__(self):
        return f'{self.get_question_type_display()} - {self.content[:50]}'


class ExamSession(models.Model):
    class Status(models.TextChoices):
        NOT_STARTED = 'not_started', _('未开始')
        IN_PROGRESS = 'in_progress', _('进行中')
        PAUSED = 'paused', _('已暂停')
        COMPLETED = 'completed', _('已完成')
        SUBMITTED = 'submitted', _('已提交')
        TERMINATED = 'terminated', _('已终止')
        EXPIRED = 'expired', _('已过期')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='sessions',
        verbose_name=_('所属考试')
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='exam_sessions',
        limit_choices_to={'role': 'student'},
        verbose_name=_('考生')
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.NOT_STARTED
    )
    
    session_token = models.CharField(_('会话令牌'), max_length=255, unique=True)
    
    ip_address = models.CharField(_('IP地址'), max_length=50, blank=True, null=True)
    user_agent = models.TextField(_('用户代理'), blank=True, null=True)
    
    start_time = models.DateTimeField(_('开始时间'), blank=True, null=True)
    end_time = models.DateTimeField(_('结束时间'), blank=True, null=True)
    actual_duration = models.IntegerField(_('实际用时(秒)'), default=0)
    
    pause_count = models.IntegerField(_('暂停次数'), default=0)
    total_pause_duration = models.IntegerField(_('总暂停时间(秒)'), default=0)
    
    tab_switch_count = models.IntegerField(_('切屏次数'), default=0)
    violation_count = models.IntegerField(_('违规次数'), default=0)
    
    answers = models.JSONField(_('答案内容'), default=dict, blank=True)
    answer_times = models.JSONField(_('答题时间记录'), default=dict, blank=True)
    
    score = models.FloatField(_('得分'), blank=True, null=True)
    max_score = models.FloatField(_('满分'), default=100.0)
    percentage = models.FloatField(_('百分比'), blank=True, null=True)
    is_passed = models.BooleanField(_('是否及格'), blank=True, null=True)
    
    auto_submitted = models.BooleanField(_('是否自动提交'), default=False)
    submit_reason = models.CharField(_('提交原因'), max_length=100, blank=True, null=True)
    
    graded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='graded_exams',
        verbose_name=_('批改人')
    )
    graded_at = models.DateTimeField(_('批改时间'), blank=True, null=True)
    grading_comment = models.TextField(_('批改评语'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('考试会话')
        verbose_name_plural = _('考试会话')
        unique_together = ['exam', 'student']
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.student.email} - {self.exam.title}'


class MonitoringEvent(models.Model):
    class Type(models.TextChoices):
        TAB_SWITCH = 'tab_switch', _('切屏')
        TAB_BLUR = 'tab_blur', _('窗口失焦')
        TAB_FOCUS = 'tab_focus', _('窗口获焦')
        FULLSCREEN_ENTER = 'fullscreen_enter', _('进入全屏')
        FULLSCREEN_EXIT = 'fullscreen_exit', _('退出全屏')
        COPY_DETECTED = 'copy_detected', _('检测到复制')
        PASTE_DETECTED = 'paste_detected', _('检测到粘贴')
        PRINT_DETECTED = 'print_detected', _('检测到打印')
        RIGHT_CLICK = 'right_click', _('右键点击')
        
        WEBCAM_ON = 'webcam_on', _('摄像头开启')
        WEBCAM_OFF = 'webcam_off', _('摄像头关闭')
        MIC_ON = 'mic_on', _('麦克风开启')
        MIC_OFF = 'mic_off', _('麦克风关闭')
        SCREEN_SHARE_ON = 'screen_share_on', _('屏幕共享开启')
        SCREEN_SHARE_OFF = 'screen_share_off', _('屏幕共享关闭')
        
        FACE_DETECTED = 'face_detected', _('检测到人脸')
        FACE_NOT_DETECTED = 'face_not_detected', _('未检测到人脸')
        MULTIPLE_FACES = 'multiple_faces', _('检测到多人')
        FACE_MOVED = 'face_moved', _('人脸移动')
        
        OBJECT_DETECTED = 'object_detected', _('检测到物体')
        PHONE_DETECTED = 'phone_detected', _('检测到手机')
        BOOK_DETECTED = 'book_detected', _('检测到书籍')
        
        AUDIO_SPIKE = 'audio_spike', _('音频异常')
        BACKGROUND_NOISE = 'background_noise', _('背景噪音')
        
        PAUSE_START = 'pause_start', _('开始暂停')
        PAUSE_END = 'pause_end', _('结束暂停')
        
        QUESTION_ANSWERED = 'question_answered', _('回答题目')
        QUESTION_SKIPPED = 'question_skipped', _('跳过题目')
        QUESTION_REVISITED = 'question_revisited', _('返回修改')
        
        SESSION_START = 'session_start', _('考试开始')
        SESSION_END = 'session_end', _('考试结束')
        AUTO_SUBMIT = 'auto_submit', _('自动提交')
        
        SYSTEM_WARNING = 'system_warning', _('系统警告')
        VIOLATION = 'violation', _('违规')
        CRITICAL_VIOLATION = 'critical_violation', _('严重违规')

    class Severity(models.TextChoices):
        LOW = 'low', _('低')
        MEDIUM = 'medium', _('中')
        HIGH = 'high', _('高')
        CRITICAL = 'critical', _('严重')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        ExamSession,
        on_delete=models.CASCADE,
        related_name='monitoring_events',
        verbose_name=_('所属会话')
    )
    
    event_type = models.CharField(
        _('事件类型'),
        max_length=50,
        choices=Type.choices
    )
    
    severity = models.CharField(
        _('严重程度'),
        max_length=20,
        choices=Severity.choices,
        default=Severity.LOW
    )
    
    title = models.CharField(_('事件标题'), max_length=200)
    description = models.TextField(_('事件描述'), blank=True, null=True)
    
    metadata = models.JSONField(_('元数据'), default=dict, blank=True)
    
    screenshot = models.ImageField(_('截图'), upload_to='monitoring/screenshots/', blank=True, null=True)
    video_clip = models.FileField(_('视频片段'), upload_to='monitoring/videos/', blank=True, null=True)
    
    is_flagged = models.BooleanField(_('是否标记'), default=False)
    flagged_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='flagged_events',
        verbose_name=_('标记人')
    )
    flag_reason = models.TextField(_('标记原因'), blank=True, null=True)
    
    is_reviewed = models.BooleanField(_('是否已审核'), default=False)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='reviewed_events',
        verbose_name=_('审核人')
    )
    review_comment = models.TextField(_('审核意见'), blank=True, null=True)
    
    timestamp = models.DateTimeField(_('发生时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('监控事件')
        verbose_name_plural = _('监控事件')
        ordering = ['-timestamp']

    def __str__(self):
        return f'{self.get_event_type_display()} - {self.timestamp}'


class ProctoringSession(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    exam_session = models.OneToOneField(
        ExamSession,
        on_delete=models.CASCADE,
        related_name='proctoring',
        verbose_name=_('考试会话')
    )
    
    proctor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='proctored_sessions',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_('监考人')
    )
    
    is_live_proctoring = models.BooleanField(_('是否实时监考'), default=False)
    is_ai_proctoring = models.BooleanField(_('是否AI监考'), default=True)
    
    ai_confidence_score = models.FloatField(_('AI置信度分数'), default=100.0)
    ai_risk_level = models.CharField(_('AI风险等级'), max_length=20, blank=True, null=True)
    
    proctor_notes = models.TextField(_('监考记录'), blank=True, null=True)
    proctor_rating = models.IntegerField(_('监考评分(1-5)'), blank=True, null=True)
    
    snapshot_interval = models.IntegerField(_('截图间隔(秒)'), default=60)
    snapshots = models.JSONField(_('截图记录'), default=list, blank=True)
    
    video_recording_url = models.URLField(_('视频录制地址'), blank=True, null=True)
    audio_recording_url = models.URLField(_('音频录制地址'), blank=True, null=True)
    screen_recording_url = models.URLField(_('屏幕录制地址'), blank=True, null=True)
    
    warnings_issued = models.IntegerField(_('发出警告次数'), default=0)
    interventions_made = models.IntegerField(_('干预次数'), default=0)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('监考会话')
        verbose_name_plural = _('监考会话')

    def __str__(self):
        return f'监考 - {self.exam_session}'


class ExamAnswer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    session = models.ForeignKey(
        ExamSession,
        on_delete=models.CASCADE,
        related_name='answer_records',
        verbose_name=_('所属会话')
    )
    question = models.ForeignKey(
        ExamQuestion,
        on_delete=models.CASCADE,
        related_name='answers',
        verbose_name=_('题目')
    )
    
    answer = models.JSONField(_('答案内容'), default=dict, blank=True)
    is_blank = models.BooleanField(_('是否未作答'), default=True)
    
    score = models.FloatField(_('得分'), blank=True, null=True)
    max_score = models.FloatField(_('满分'), default=0)
    
    is_correct = models.BooleanField(_('是否正确'), blank=True, null=True)
    is_partial = models.BooleanField(_('是否部分正确'), default=False)
    
    time_spent = models.IntegerField(_('用时(秒)'), default=0)
    attempts = models.IntegerField(_('修改次数'), default=0)
    
    is_flagged = models.BooleanField(_('是否标记'), default=False)
    flag_reason = models.TextField(_('标记原因'), blank=True, null=True)
    
    grading_comment = models.TextField(_('批改评语'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('考试答案')
        verbose_name_plural = _('考试答案')
        unique_together = ['session', 'question']
        ordering = ['question__order']

    def __str__(self):
        return f'{self.session.student} - Q{self.question.order}'
