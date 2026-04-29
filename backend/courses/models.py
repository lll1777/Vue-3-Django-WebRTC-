from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
from django.utils.text import slugify
import uuid


class CourseCategory(models.Model):
    name = models.CharField(_('分类名称'), max_length=100)
    slug = models.SlugField(_('别名'), unique=True, blank=True)
    parent = models.ForeignKey(
        'self',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='children',
        verbose_name=_('父分类')
    )
    description = models.TextField(_('描述'), blank=True, null=True)
    icon = models.ImageField(_('图标'), upload_to='categories/', blank=True, null=True)
    order = models.IntegerField(_('排序'), default=0)
    is_active = models.BooleanField(_('是否启用'), default=True)

    class Meta:
        verbose_name = _('课程分类')
        verbose_name_plural = _('课程分类')
        ordering = ['order', 'name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Course(models.Model):
    class Status(models.TextChoices):
        DRAFT = 'draft', _('草稿')
        PUBLISHED = 'published', _('已发布')
        ARCHIVED = 'archived', _('已归档')

    class Type(models.TextChoices):
        LIVE = 'live', _('直播课程')
        RECORDED = 'recorded', _('录播课程')
        HYBRID = 'hybrid', _('混合课程')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(_('课程标题'), max_length=200)
    slug = models.SlugField(_('别名'), unique=True, blank=True)
    description = models.TextField(_('课程描述'))
    short_description = models.CharField(_('简短描述'), max_length=500, blank=True)
    
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='taught_courses',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_('授课教师')
    )
    
    category = models.ForeignKey(
        CourseCategory,
        on_delete=models.SET_NULL,
        null=True,
        related_name='courses',
        verbose_name=_('课程分类')
    )
    
    course_type = models.CharField(
        _('课程类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.LIVE
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT
    )
    
    thumbnail = models.ImageField(_('课程封面'), upload_to='courses/thumbnails/', blank=True, null=True)
    price = models.DecimalField(_('价格'), max_digits=10, decimal_places=2, default=0)
    original_price = models.DecimalField(_('原价'), max_digits=10, decimal_places=2, blank=True, null=True)
    
    total_hours = models.FloatField(_('总课时(小时)'), default=0)
    total_lessons = models.IntegerField(_('总课节数'), default=0)
    
    students_count = models.IntegerField(_('学生数量'), default=0)
    max_students = models.IntegerField(_('最大学生数'), blank=True, null=True)
    rating = models.FloatField(_('评分'), default=5.0)
    
    is_featured = models.BooleanField(_('是否精选'), default=False)
    is_free = models.BooleanField(_('是否免费'), default=False)
    
    start_date = models.DateTimeField(_('开始日期'), blank=True, null=True)
    end_date = models.DateTimeField(_('结束日期'), blank=True, null=True)
    
    syllabus = models.TextField(_('课程大纲'), blank=True, null=True)
    prerequisites = models.TextField(_('前置条件'), blank=True, null=True)
    learning_outcomes = models.TextField(_('学习成果'), blank=True, null=True)
    
    tags = models.JSONField(_('标签'), default=list, blank=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('课程')
        verbose_name_plural = _('课程')
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title, allow_unicode=True)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Lesson(models.Model):
    class Type(models.TextChoices):
        VIDEO = 'video', _('视频')
        LIVE = 'live', _('直播')
        DOCUMENT = 'document', _('文档')
        QUIZ = 'quiz', _('测验')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lessons',
        verbose_name=_('所属课程')
    )
    title = models.CharField(_('课节标题'), max_length=200)
    description = models.TextField(_('课节描述'), blank=True, null=True)
    lesson_type = models.CharField(
        _('课节类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.VIDEO
    )
    
    video_url = models.URLField(_('视频地址'), blank=True, null=True)
    video_duration = models.IntegerField(_('视频时长(秒)'), default=0)
    
    room_id = models.CharField(_('直播房间ID'), max_length=100, blank=True, null=True)
    live_start_time = models.DateTimeField(_('直播开始时间'), blank=True, null=True)
    live_end_time = models.DateTimeField(_('直播结束时间'), blank=True, null=True)
    is_recording = models.BooleanField(_('是否录制'), default=True)
    
    document_url = models.FileField(_('文档'), upload_to='lessons/documents/', blank=True, null=True)
    
    order = models.IntegerField(_('排序'), default=0)
    is_published = models.BooleanField(_('是否发布'), default=False)
    is_free = models.BooleanField(_('是否免费'), default=False)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('课节')
        verbose_name_plural = _('课节')
        ordering = ['order', 'created_at']

    def __str__(self):
        return f'{self.course.title} - {self.title}'


class Enrollment(models.Model):
    class Status(models.TextChoices):
        ENROLLED = 'enrolled', _('已报名')
        COMPLETED = 'completed', _('已完成')
        DROPPED = 'dropped', _('已退学')
        SUSPENDED = 'suspended', _('已暂停')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='enrollments',
        limit_choices_to={'role': 'student'},
        verbose_name=_('学生')
    )
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='enrollments',
        verbose_name=_('课程')
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.ENROLLED
    )
    
    progress = models.FloatField(_('学习进度(%)'), default=0)
    completed_lessons = models.IntegerField(_('已完成课节数'), default=0)
    
    enrollment_date = models.DateTimeField(_('报名时间'), auto_now_add=True)
    last_active_date = models.DateTimeField(_('最后活跃时间'), blank=True, null=True)
    completion_date = models.DateTimeField(_('完成时间'), blank=True, null=True)
    
    final_grade = models.FloatField(_('最终成绩'), blank=True, null=True)
    certificate_issued = models.BooleanField(_('是否颁发证书'), default=False)

    class Meta:
        verbose_name = _('报名记录')
        verbose_name_plural = _('报名记录')
        unique_together = ['student', 'course']
        ordering = ['-enrollment_date']

    def __str__(self):
        return f'{self.student.email} - {self.course.title}'


class LessonProgress(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='lesson_progress',
        limit_choices_to={'role': 'student'},
        verbose_name=_('学生')
    )
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name='progress',
        verbose_name=_('课节')
    )
    
    is_completed = models.BooleanField(_('是否完成'), default=False)
    watch_duration = models.IntegerField(_('观看时长(秒)'), default=0)
    last_watch_position = models.IntegerField(_('最后观看位置(秒)'), default=0)
    
    first_accessed = models.DateTimeField(_('首次访问时间'), auto_now_add=True)
    last_accessed = models.DateTimeField(_('最后访问时间'), auto_now=True)
    completed_at = models.DateTimeField(_('完成时间'), blank=True, null=True)

    class Meta:
        verbose_name = _('课节进度')
        verbose_name_plural = _('课节进度')
        unique_together = ['student', 'lesson']

    def __str__(self):
        return f'{self.student.email} - {self.lesson.title}'
