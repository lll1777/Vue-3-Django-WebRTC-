from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import uuid


class LearningActivity(models.Model):
    class ActivityType(models.TextChoices):
        COURSE_VIEW = 'course_view', _('浏览课程')
        LESSON_VIEW = 'lesson_view', _('浏览课节')
        VIDEO_PLAY = 'video_play', _('播放视频')
        VIDEO_PAUSE = 'video_pause', _('暂停视频')
        VIDEO_COMPLETE = 'video_complete', _('完成视频')
        ASSIGNMENT_START = 'assignment_start', _('开始作业')
        ASSIGNMENT_SUBMIT = 'assignment_submit', _('提交作业')
        EXAM_START = 'exam_start', _('开始考试')
        EXAM_SUBMIT = 'exam_submit', _('提交考试')
        WHITEBOARD_DRAW = 'whiteboard_draw', _('白板绘图')
        CHAT_MESSAGE = 'chat_message', _('发送消息')
        RAISE_HAND = 'raise_hand', _('举手')
        ROOM_JOIN = 'room_join', _('加入房间')
        ROOM_LEAVE = 'room_leave', _('离开房间')
        SCREEN_SHARE = 'screen_share', _('屏幕共享')
        INTERACTION = 'interaction', _('互动')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_activities',
        verbose_name=_('用户')
    )
    
    activity_type = models.CharField(
        _('活动类型'),
        max_length=50,
        choices=ActivityType.choices
    )
    
    course = models.ForeignKey(
        'courses.Course',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        verbose_name=_('课程')
    )
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        verbose_name=_('课节')
    )
    assignment = models.ForeignKey(
        'assignments.Assignment',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        verbose_name=_('作业')
    )
    exam = models.ForeignKey(
        'exams.Exam',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        verbose_name=_('考试')
    )
    room = models.ForeignKey(
        'webrtc.Room',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='activities',
        verbose_name=_('房间')
    )
    
    duration = models.IntegerField(_('持续时间(秒)'), default=0)
    score = models.FloatField(_('相关分数'), blank=True, null=True)
    
    metadata = models.JSONField(_('元数据'), default=dict, blank=True)
    
    ip_address = models.CharField(_('IP地址'), max_length=50, blank=True, null=True)
    user_agent = models.TextField(_('用户代理'), blank=True, null=True)
    
    timestamp = models.DateTimeField(_('时间戳'), auto_now_add=True)

    class Meta:
        verbose_name = _('学习活动')
        verbose_name_plural = _('学习活动')
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'activity_type', 'timestamp']),
            models.Index(fields=['course', 'timestamp']),
            models.Index(fields=['timestamp']),
        ]

    def __str__(self):
        return f'{self.user.email} - {self.get_activity_type_display()} - {self.timestamp}'


class DailyStudyRecord(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='daily_study_records',
        verbose_name=_('用户')
    )
    
    date = models.DateField(_('日期'))
    
    total_study_time = models.IntegerField(_('总学习时间(秒)'), default=0)
    active_time = models.IntegerField(_('活跃时间(秒)'), default=0)
    idle_time = models.IntegerField(_('闲置时间(秒)'), default=0)
    
    lessons_completed = models.IntegerField(_('完成课节数'), default=0)
    assignments_submitted = models.IntegerField(_('提交作业数'), default=0)
    exams_taken = models.IntegerField(_('参加考试数'), default=0)
    
    rooms_joined = models.IntegerField(_('加入房间数'), default=0)
    chat_messages = models.IntegerField(_('发送消息数'), default=0)
    interactions = models.IntegerField(_('互动次数'), default=0)
    
    focus_score = models.FloatField(_('专注度评分(0-100)'), default=0)
    efficiency_score = models.FloatField(_('效率评分(0-100)'), default=0)
    
    metadata = models.JSONField(_('元数据'), default=dict, blank=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('每日学习记录')
        verbose_name_plural = _('每日学习记录')
        unique_together = ['user', 'date']
        ordering = ['-date']
        indexes = [
            models.Index(fields=['user', 'date']),
            models.Index(fields=['date']),
        ]

    def __str__(self):
        return f'{self.user.email} - {self.date}'


class CourseAnalytics(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.OneToOneField(
        'courses.Course',
        on_delete=models.CASCADE,
        related_name='analytics',
        verbose_name=_('课程')
    )
    
    total_students = models.IntegerField(_('总学生数'), default=0)
    active_students = models.IntegerField(_('活跃学生数'), default=0)
    completed_students = models.IntegerField(_('完成学生数'), default=0)
    dropped_students = models.IntegerField(_('退课学生数'), default=0)
    
    average_progress = models.FloatField(_('平均进度(%)'), default=0)
    average_score = models.FloatField(_('平均分数'), default=0)
    pass_rate = models.FloatField(_('通过率(%)'), default=0)
    
    total_study_hours = models.FloatField(_('总学习时长(小时)'), default=0)
    average_study_hours = models.FloatField(_('平均学习时长(小时/人)'), default=0)
    
    total_lessons_completed = models.IntegerField(_('总完成课节数'), default=0)
    total_assignments_submitted = models.IntegerField(_('总提交作业数'), default=0)
    total_exams_taken = models.IntegerField(_('总参加考试数'), default=0)
    
    engagement_score = models.FloatField(_('参与度评分(0-100)'), default=0)
    satisfaction_score = models.FloatField(_('满意度评分(0-100)'), default=0)
    
    weekly_trend = models.JSONField(_('每周趋势'), default=list, blank=True)
    daily_heatmap = models.JSONField(_('每日热力图'), default=dict, blank=True)
    
    metadata = models.JSONField(_('元数据'), default=dict, blank=True)
    
    last_updated = models.DateTimeField(_('最后更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('课程分析')
        verbose_name_plural = _('课程分析')

    def __str__(self):
        return f'课程分析 - {self.course.title}'


class StudentAnalytics(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='analytics',
        limit_choices_to={'role': 'student'},
        verbose_name=_('学生')
    )
    
    total_courses_enrolled = models.IntegerField(_('总报名课程数'), default=0)
    courses_in_progress = models.IntegerField(_('进行中课程数'), default=0)
    courses_completed = models.IntegerField(_('已完成课程数'), default=0)
    
    total_study_hours = models.FloatField(_('总学习时长(小时)'), default=0)
    average_daily_study = models.FloatField(_('平均每日学习时长(小时)'), default=0)
    
    total_lessons_completed = models.IntegerField(_('总完成课节数'), default=0)
    total_assignments_submitted = models.IntegerField(_('总提交作业数'), default=0)
    assignments_on_time = models.IntegerField(_('按时提交作业数'), default=0)
    assignments_late = models.IntegerField(_('迟交作业数'), default=0)
    
    total_exams_taken = models.IntegerField(_('总参加考试数'), default=0)
    exams_passed = models.IntegerField(_('通过考试数'), default=0)
    
    average_assignment_score = models.FloatField(_('平均作业分数'), default=0)
    average_exam_score = models.FloatField(_('平均考试分数'), default=0)
    overall_gpa = models.FloatField(_('综合GPA'), default=0)
    
    engagement_score = models.FloatField(_('参与度评分(0-100)'), default=0)
    focus_score = models.FloatField(_('专注度评分(0-100)'), default=0)
    efficiency_score = models.FloatField(_('效率评分(0-100)'), default=0)
    
    learning_style = models.CharField(_('学习风格'), max_length=50, blank=True, null=True)
    peak_study_times = models.JSONField(_('高峰学习时间'), default=list, blank=True)
    weekly_pattern = models.JSONField(_('每周学习模式'), default=dict, blank=True)
    
    strengths = models.JSONField(_('优势领域'), default=list, blank=True)
    weaknesses = models.JSONField(_('薄弱领域'), default=list, blank=True)
    recommendations = models.JSONField(_('学习建议'), default=list, blank=True)
    
    streak_days = models.IntegerField(_('连续学习天数'), default=0)
    longest_streak = models.IntegerField(_('最长连续学习天数'), default=0)
    
    risk_level = models.CharField(
        _('风险等级'),
        max_length=20,
        choices=[
            ('low', _('低风险')),
            ('medium', _('中等风险')),
            ('high', _('高风险')),
            ('critical', _('极危风险')),
        ],
        default='low'
    )
    
    metadata = models.JSONField(_('元数据'), default=dict, blank=True)
    
    last_updated = models.DateTimeField(_('最后更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('学生分析')
        verbose_name_plural = _('学生分析')

    def __str__(self):
        return f'学生分析 - {self.student.email}'


class TeacherAnalytics(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    teacher = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teacher_analytics',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_('教师')
    )
    
    total_courses_taught = models.IntegerField(_('总教授课程数'), default=0)
    total_students = models.IntegerField(_('总学生数'), default=0)
    
    total_teaching_hours = models.FloatField(_('总授课时长(小时)'), default=0)
    average_class_size = models.FloatField(_('平均班级规模'), default=0)
    
    average_course_rating = models.FloatField(_('平均课程评分'), default=0)
    student_satisfaction = models.FloatField(_('学生满意度(%)'), default=0)
    
    average_assignment_turnaround = models.FloatField(_('平均批改周期(小时)'), default=0)
    assignments_graded = models.IntegerField(_('已批改作业数'), default=0)
    exams_graded = models.IntegerField(_('已批改考试数'), default=0)
    
    total_live_sessions = models.IntegerField(_('总直播课数'), default=0)
    average_attendance_rate = models.FloatField(_('平均出勤率(%)'), default=0)
    average_interaction_rate = models.FloatField(_('平均互动率(%)'), default=0)
    
    course_completion_rate = models.FloatField(_('课程完成率(%)'), default=0)
    average_student_progress = models.FloatField(_('学生平均进度(%)'), default=0)
    
    teaching_effectiveness = models.FloatField(_('教学效果评分(0-100)'), default=0)
    engagement_score = models.FloatField(_('参与度评分(0-100)'), default=0)
    
    peak_teaching_times = models.JSONField(_('高峰授课时间'), default=list, blank=True)
    weekly_schedule = models.JSONField(_('每周课表模式'), default=dict, blank=True)
    
    strengths = models.JSONField(_('教学优势'), default=list, blank=True)
    areas_for_improvement = models.JSONField(_('改进领域'), default=list, blank=True)
    
    metadata = models.JSONField(_('元数据'), default=dict, blank=True)
    
    last_updated = models.DateTimeField(_('最后更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('教师分析')
        verbose_name_plural = _('教师分析')

    def __str__(self):
        return f'教师分析 - {self.teacher.email}'


class LearningPath(models.Model):
    class Status(models.TextChoices):
        ACTIVE = 'active', _('进行中')
        COMPLETED = 'completed', _('已完成')
        ABANDONED = 'abandoned', _('已放弃')
        RECOMMENDED = 'recommended', _('推荐中')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='learning_paths',
        verbose_name=_('用户')
    )
    
    name = models.CharField(_('路径名称'), max_length=200)
    description = models.TextField(_('路径描述'), blank=True, null=True)
    
    courses = models.JSONField(_('课程列表'), default=list, blank=True)
    current_course_index = models.IntegerField(_('当前课程索引'), default=0)
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.RECOMMENDED
    )
    
    progress = models.FloatField(_('进度(%)'), default=0)
    estimated_total_hours = models.FloatField(_('预计总时长(小时)'), default=0)
    actual_hours_spent = models.FloatField(_('实际用时(小时)'), default=0)
    
    prerequisites_met = models.BooleanField(_('前置条件满足'), default=True)
    prerequisites = models.JSONField(_('前置条件'), default=list, blank=True)
    
    goals = models.JSONField(_('学习目标'), default=list, blank=True)
    milestones = models.JSONField(_('里程碑'), default=list, blank=True)
    
    metadata = models.JSONField(_('元数据'), default=dict, blank=True)
    
    started_at = models.DateTimeField(_('开始时间'), blank=True, null=True)
    completed_at = models.DateTimeField(_('完成时间'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('学习路径')
        verbose_name_plural = _('学习路径')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} - {self.user.email}'


class SkillProgress(models.Model):
    class Level(models.TextChoices):
        BEGINNER = 'beginner', _('初学者')
        NOVICE = 'novice', _('入门级')
        INTERMEDIATE = 'intermediate', _('中级')
        ADVANCED = 'advanced', _('高级')
        EXPERT = 'expert', _('专家级')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='skill_progress',
        verbose_name=_('用户')
    )
    
    skill_name = models.CharField(_('技能名称'), max_length=100)
    skill_category = models.CharField(_('技能分类'), max_length=100, blank=True, null=True)
    
    level = models.CharField(
        _('等级'),
        max_length=20,
        choices=Level.choices,
        default=Level.BEGINNER
    )
    
    proficiency = models.FloatField(_('熟练度(0-100)'), default=0)
    experience_points = models.IntegerField(_('经验值'), default=0)
    
    courses_taken = models.IntegerField(_('学习课程数'), default=0)
    assessments_passed = models.IntegerField(_('通过评估数'), default=0)
    practice_hours = models.FloatField(_('练习时长(小时)'), default=0)
    
    last_practiced = models.DateTimeField(_('最近练习时间'), blank=True, null=True)
    
    strengths = models.JSONField(_('优势'), default=list, blank=True)
    areas_to_improve = models.JSONField(_('待改进'), default=list, blank=True)
    
    metadata = models.JSONField(_('元数据'), default=dict, blank=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('技能进度')
        verbose_name_plural = _('技能进度')
        unique_together = ['user', 'skill_name']
        ordering = ['-proficiency', '-updated_at']

    def __str__(self):
        return f'{self.skill_name} - {self.user.email}'
