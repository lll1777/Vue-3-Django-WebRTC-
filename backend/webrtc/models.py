from django.db import models
from django.conf import settings
from django.utils.translation import gettext_lazy as _
import uuid
import json


class Room(models.Model):
    class Status(models.TextChoices):
        SCHEDULED = 'scheduled', _('已预约')
        LIVE = 'live', _('直播中')
        ENDED = 'ended', _('已结束')
        RECORDED = 'recorded', _('已录制')

    class Type(models.TextChoices):
        CLASS = 'class', _('课堂')
        EXAM = 'exam', _('考试')
        MEETING = 'meeting', _('会议')
        RECORDING = 'recording', _('录播')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_('房间名称'), max_length=200)
    room_type = models.CharField(
        _('房间类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.CLASS
    )
    
    teacher = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='hosted_rooms',
        limit_choices_to={'role': 'teacher'},
        verbose_name=_('主持人/教师')
    )
    
    lesson = models.ForeignKey(
        'courses.Lesson',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rooms',
        verbose_name=_('关联课节')
    )
    
    exam = models.ForeignKey(
        'exam.Exam',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='rooms',
        verbose_name=_('关联考试')
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.SCHEDULED
    )
    
    max_participants = models.IntegerField(_('最大参与人数'), default=50)
    current_participants = models.IntegerField(_('当前参与人数'), default=0)
    
    scheduled_start = models.DateTimeField(_('预定开始时间'), blank=True, null=True)
    scheduled_end = models.DateTimeField(_('预定结束时间'), blank=True, null=True)
    actual_start = models.DateTimeField(_('实际开始时间'), blank=True, null=True)
    actual_end = models.DateTimeField(_('实际结束时间'), blank=True, null=True)
    
    is_recording = models.BooleanField(_('是否录制'), default=False)
    recording_url = models.URLField(_('录制视频地址'), blank=True, null=True)
    
    room_config = models.JSONField(_('房间配置'), default=dict, blank=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('房间')
        verbose_name_plural = _('房间')
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.name} ({self.id})'

    def get_config(self):
        default_config = {
            'audio_enabled': True,
            'video_enabled': True,
            'screen_share_enabled': True,
            'whiteboard_enabled': True,
            'chat_enabled': True,
            'raise_hand_enabled': True,
            'recording_enabled': True,
            'layout': 'grid',
            'max_resolution': '1080p',
            'codec': 'vp8'
        }
        if isinstance(self.room_config, dict):
            return {**default_config, **self.room_config}
        return default_config


class Participant(models.Model):
    class Role(models.TextChoices):
        HOST = 'host', _('主持人')
        CO_HOST = 'co_host', _('联席主持人')
        PARTICIPANT = 'participant', _('参与者')
        VIEWER = 'viewer', _('观众')

    class Status(models.TextChoices):
        JOINED = 'joined', _('已加入')
        LEFT = 'left', _('已离开')
        DISCONNECTED = 'disconnected', _('连接中断')
        KICKED = 'kicked', _('被踢出')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(
        Room,
        on_delete=models.CASCADE,
        related_name='participants',
        verbose_name=_('房间')
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='room_participations',
        verbose_name=_('用户')
    )
    
    role = models.CharField(
        _('角色'),
        max_length=20,
        choices=Role.choices,
        default=Role.PARTICIPANT
    )
    
    status = models.CharField(
        _('状态'),
        max_length=20,
        choices=Status.choices,
        default=Status.JOINED
    )
    
    stream_id = models.CharField(_('流ID'), max_length=100, blank=True, null=True)
    peer_id = models.CharField(_('Peer ID'), max_length=100, blank=True, null=True)
    
    audio_enabled = models.BooleanField(_('音频开启'), default=True)
    video_enabled = models.BooleanField(_('视频开启'), default=True)
    screen_sharing = models.BooleanField(_('屏幕共享'), default=False)
    
    hand_raised = models.BooleanField(_('举手状态'), default=False)
    hand_raised_time = models.DateTimeField(_('举手时间'), blank=True, null=True)
    
    is_muted = models.BooleanField(_('是否被静音'), default=False)
    is_visible = models.BooleanField(_('是否可见'), default=True)
    
    join_time = models.DateTimeField(_('加入时间'), auto_now_add=True)
    leave_time = models.DateTimeField(_('离开时间'), blank=True, null=True)
    duration = models.IntegerField(_('参与时长(秒)'), default=0)
    
    last_active = models.DateTimeField(_('最后活跃时间'), auto_now=True)

    class Meta:
        verbose_name = _('参与者')
        verbose_name_plural = _('参与者')
        unique_together = ['room', 'user']
        ordering = ['join_time']

    def __str__(self):
        return f'{self.user.email} in {self.room.name}'


class Whiteboard(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.OneToOneField(
        Room,
        on_delete=models.CASCADE,
        related_name='whiteboard',
        verbose_name=_('关联房间')
    )
    
    name = models.CharField(_('白板名称'), max_length=100, default='主白板')
    background_color = models.CharField(_('背景颜色'), max_length=20, default='#ffffff')
    current_page = models.IntegerField(_('当前页'), default=1)
    total_pages = models.IntegerField(_('总页数'), default=1)
    
    is_locked = models.BooleanField(_('是否锁定'), default=False)
    locked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name=_('锁定人')
    )
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('白板')
        verbose_name_plural = _('白板')

    def __str__(self):
        return f'{self.name} - {self.room.name}'


class WhiteboardPage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    whiteboard = models.ForeignKey(
        Whiteboard,
        on_delete=models.CASCADE,
        related_name='pages',
        verbose_name=_('白板')
    )
    
    page_number = models.IntegerField(_('页码'), default=1)
    background_image = models.ImageField(_('背景图片'), upload_to='whiteboards/', blank=True, null=True)
    background_color = models.CharField(_('背景颜色'), max_length=20, default='#ffffff')
    
    elements = models.JSONField(_('画布元素'), default=list, blank=True)
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('白板页')
        verbose_name_plural = _('白板页')
        unique_together = ['whiteboard', 'page_number']
        ordering = ['page_number']

    def __str__(self):
        return f'Page {self.page_number} - {self.whiteboard.name}'


class WhiteboardElement(models.Model):
    class Type(models.TextChoices):
        PENCIL = 'pencil', _('铅笔')
        LINE = 'line', _('直线')
        RECTANGLE = 'rectangle', _('矩形')
        CIRCLE = 'circle', _('圆形')
        ELLIPSE = 'ellipse', _('椭圆')
        TEXT = 'text', _('文本')
        IMAGE = 'image', _('图片')
        ARROW = 'arrow', _('箭头')
        HIGHLIGHTER = 'highlighter', _('荧光笔')
        ERASER = 'eraser', _('橡皮擦')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    page = models.ForeignKey(
        WhiteboardPage,
        on_delete=models.CASCADE,
        related_name='element_records',
        verbose_name=_('白板页')
    )
    
    element_type = models.CharField(
        _('元素类型'),
        max_length=20,
        choices=Type.choices
    )
    
    element_id = models.CharField(_('前端元素ID'), max_length=100)
    data = models.JSONField(_('元素数据'), default=dict)
    
    color = models.CharField(_('颜色'), max_length=20, default='#000000')
    stroke_width = models.FloatField(_('线条宽度'), default=2)
    opacity = models.FloatField(_('透明度'), default=1.0)
    
    x = models.FloatField(_('X坐标'), default=0)
    y = models.FloatField(_('Y坐标'), default=0)
    width = models.FloatField(_('宽度'), default=0)
    height = models.FloatField(_('高度'), default=0)
    rotation = models.FloatField(_('旋转角度'), default=0)
    
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='created_elements',
        verbose_name=_('创建者')
    )
    
    is_removed = models.BooleanField(_('是否删除'), default=False)
    removed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='removed_elements',
        verbose_name=_('删除者')
    )
    
    created_at = models.DateTimeField(_('创建时间'), auto_now_add=True)
    updated_at = models.DateTimeField(_('更新时间'), auto_now=True)

    class Meta:
        verbose_name = _('白板元素')
        verbose_name_plural = _('白板元素')
        ordering = ['created_at']

    def __str__(self):
        return f'{self.get_element_type_display()} - {self.element_id}'


class RoomMessage(models.Model):
    class Type(models.TextChoices):
        CHAT = 'chat', _('聊天')
        ANNOUNCEMENT = 'announcement', _('公告')
        SYSTEM = 'system', _('系统消息')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    room = models.ForeignKey(
        Room,
        on_delete=models.CASCADE,
        related_name='messages',
        verbose_name=_('房间')
    )
    
    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='sent_room_messages',
        verbose_name=_('发送者')
    )
    
    message_type = models.CharField(
        _('消息类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.CHAT
    )
    
    content = models.TextField(_('消息内容'))
    attachments = models.JSONField(_('附件'), default=list, blank=True)
    
    is_private = models.BooleanField(_('是否私聊'), default=False)
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='received_private_messages',
        verbose_name=_('接收者')
    )
    
    is_read = models.BooleanField(_('是否已读'), default=False)
    read_at = models.DateTimeField(_('阅读时间'), blank=True, null=True)
    
    created_at = models.DateTimeField(_('发送时间'), auto_now_add=True)

    class Meta:
        verbose_name = _('房间消息')
        verbose_name_plural = _('房间消息')
        ordering = ['created_at']

    def __str__(self):
        return f'{self.sender} - {self.content[:50]}'


class StreamRecord(models.Model):
    class Type(models.TextChoices):
        CAMERA = 'camera', _('摄像头')
        SCREEN = 'screen', _('屏幕共享')
        AUDIO = 'audio', _('纯音频')

    class Quality(models.TextChoices):
        LOW = 'low', _('低清(360p)')
        MEDIUM = 'medium', _('标清(720p)')
        HIGH = 'high', _('高清(1080p)')
        ULTRA = 'ultra', _('超清(4K)')

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    participant = models.ForeignKey(
        Participant,
        on_delete=models.CASCADE,
        related_name='stream_records',
        verbose_name=_('参与者')
    )
    
    stream_type = models.CharField(
        _('流类型'),
        max_length=20,
        choices=Type.choices,
        default=Type.CAMERA
    )
    
    stream_id = models.CharField(_('流ID'), max_length=100)
    quality = models.CharField(
        _('画质'),
        max_length=20,
        choices=Quality.choices,
        default=Quality.MEDIUM
    )
    
    bitrate = models.IntegerField(_('比特率(kbps)'), default=0)
    fps = models.IntegerField(_('帧率'), default=30)
    
    ice_servers = models.JSONField(_('ICE服务器'), default=list, blank=True)
    ice_candidates = models.JSONField(_('ICE候选'), default=list, blank=True)
    
    sdp_offer = models.TextField(_('SDP Offer'), blank=True, null=True)
    sdp_answer = models.TextField(_('SDP Answer'), blank=True, null=True)
    
    is_active = models.BooleanField(_('是否活跃'), default=True)
    started_at = models.DateTimeField(_('开始时间'), auto_now_add=True)
    ended_at = models.DateTimeField(_('结束时间'), blank=True, null=True)
    duration = models.IntegerField(_('时长(秒)'), default=0)

    class Meta:
        verbose_name = _('流记录')
        verbose_name_plural = _('流记录')
        ordering = ['-started_at']

    def __str__(self):
        return f'{self.stream_type} - {self.stream_id}'
