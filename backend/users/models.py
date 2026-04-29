from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.utils.translation import gettext_lazy as _


class UserManager(BaseUserManager):
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError(_('The Email field must be set'))
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('role', User.Role.ADMIN)

        if extra_fields.get('is_staff') is not True:
            raise ValueError(_('Superuser must have is_staff=True.'))
        if extra_fields.get('is_superuser') is not True:
            raise ValueError(_('Superuser must have is_superuser=True.'))

        return self.create_user(email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        STUDENT = 'student', _('学生')
        TEACHER = 'teacher', _('教师')
        ADMIN = 'admin', _('管理员')

    username = None
    email = models.EmailField(_('邮箱地址'), unique=True)
    role = models.CharField(
        max_length=20,
        choices=Role.choices,
        default=Role.STUDENT,
        verbose_name=_('角色')
    )
    phone = models.CharField(_('手机号'), max_length=20, blank=True, null=True)
    avatar = models.ImageField(_('头像'), upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(_('个人简介'), blank=True, null=True)
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    objects = UserManager()

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = _('用户')
        verbose_name_plural = _('用户')

    def __str__(self):
        return self.email

    @property
    def is_student(self):
        return self.role == self.Role.STUDENT

    @property
    def is_teacher(self):
        return self.role == self.Role.TEACHER

    @property
    def is_admin(self):
        return self.role == self.Role.ADMIN


class StudentProfile(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='student_profile',
        verbose_name=_('用户')
    )
    student_id = models.CharField(_('学号'), max_length=50, unique=True, blank=True, null=True)
    grade = models.CharField(_('年级'), max_length=50, blank=True, null=True)
    school = models.CharField(_('学校'), max_length=100, blank=True, null=True)
    major = models.CharField(_('专业'), max_length=100, blank=True, null=True)
    enrollment_date = models.DateField(_('入学日期'), blank=True, null=True)
    total_study_hours = models.FloatField(_('总学习时长(小时)'), default=0)
    completed_courses = models.IntegerField(_('已完成课程数'), default=0)

    class Meta:
        verbose_name = _('学生档案')
        verbose_name_plural = _('学生档案')

    def __str__(self):
        return f'{self.user.email} - 学生档案'


class TeacherProfile(models.Model):
    class Title(models.TextChoices):
        LECTURER = 'lecturer', _('讲师')
        ASSOCIATE_PROFESSOR = 'associate_professor', _('副教授')
        PROFESSOR = 'professor', _('教授')
        TEACHING_ASSISTANT = 'ta', _('助教')

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='teacher_profile',
        verbose_name=_('用户')
    )
    teacher_id = models.CharField(_('工号'), max_length=50, unique=True, blank=True, null=True)
    title = models.CharField(
        _('职称'),
        max_length=50,
        choices=Title.choices,
        default=Title.LECTURER
    )
    department = models.CharField(_('院系'), max_length=100, blank=True, null=True)
    specialization = models.TextField(_('专长领域'), blank=True, null=True)
    total_teaching_hours = models.FloatField(_('总授课时长(小时)'), default=0)
    total_students = models.IntegerField(_('总学生数'), default=0)
    rating = models.FloatField(_('评分'), default=5.0)

    class Meta:
        verbose_name = _('教师档案')
        verbose_name_plural = _('教师档案')

    def __str__(self):
        return f'{self.user.email} - 教师档案'
