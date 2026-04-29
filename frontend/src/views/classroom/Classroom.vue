<template>
  <div class="classroom-container" :class="{ 'sidebar-open': showSidebar }">
    <div class="classroom-main">
      <div class="classroom-header">
        <div class="header-left">
          <el-button type="text" @click="leaveRoom">
            <el-icon><ArrowLeft /></el-icon>
            返回
          </el-button>
          <h2 class="room-title">{{ classroomStore.roomName }}</h2>
          <el-tag :type="classroomStore.isHost ? 'success' : 'info'">
            {{ classroomStore.isHost ? '主持人' : '参与者' }}
          </el-tag>
        </div>
        
        <div class="header-right">
          <div class="participants-info">
            <el-icon><User /></el-icon>
            <span>{{ classroomStore.participantCount }} 人在线</span>
          </div>
          
          <el-button-group>
            <el-button @click="showSidebar = !showSidebar">
              <el-icon><ChatDotRound /></el-icon>
              聊天
              <el-badge :value="unreadMessages" :hidden="unreadMessages === 0" class="item" />
            </el-button>
            <el-button @click="toggleParticipantsPanel">
              <el-icon><User /></el-icon>
              参与者
            </el-button>
          </el-button-group>
        </div>
      </div>
      
      <div class="classroom-body">
        <div class="video-grid">
          <div 
            v-if="classroomStore.localStream" 
            class="video-item local-video"
            :class="{ 'video-minimized': remoteVideos.length > 0 }"
          >
            <video 
              ref="localVideoRef" 
              autoplay 
              muted 
              playsinline
              class="video-element"
            />
            <div class="video-overlay">
              <span class="user-name">我 ({{ authStore.userName }})</span>
              <div class="media-status">
                <el-icon v-if="classroomStore.isAudioEnabled"><Microphone /></el-icon>
                <el-icon v-else class="muted"><MicrophoneOff /></el-icon>
                <el-icon v-if="classroomStore.isVideoEnabled"><VideoCamera /></el-icon>
                <el-icon v-else class="muted"><VideoCameraOff /></el-icon>
              </div>
            </div>
          </div>
          
          <div 
            v-for="(stream, userId) in remoteVideos" 
            :key="userId" 
            class="video-item"
          >
            <video 
              :ref="el => { remoteVideoRefs[userId] = el }"
              autoplay 
              playsinline
              class="video-element"
              :srcObject="stream"
            />
            <div class="video-overlay">
              <span class="user-name">{{ getParticipantName(userId) }}</span>
              <div class="media-status">
                <el-icon v-if="isParticipantAudioEnabled(userId)"><Microphone /></el-icon>
                <el-icon v-else class="muted"><MicrophoneOff /></el-icon>
                <el-icon v-if="isParticipantVideoEnabled(userId)"><VideoCamera /></el-icon>
                <el-icon v-else class="muted"><VideoCameraOff /></el-icon>
              </div>
            </div>
          </div>
          
          <div v-if="classroomStore.isScreenSharing" class="video-item screen-share">
            <video 
              ref="screenVideoRef" 
              autoplay 
              playsinline
              class="video-element"
              :srcObject="classroomStore.screenStream"
            />
            <div class="video-overlay">
              <span class="user-name">屏幕共享 - {{ authStore.userName }}</span>
            </div>
          </div>
          
          <div 
            v-if="!classroomStore.localStream && remoteVideos.size === 0" 
            class="video-placeholder"
          >
            <el-icon class="placeholder-icon"><VideoCamera /></el-icon>
            <p class="placeholder-text">正在连接到教室...</p>
            <p v-if="classroomStore.error" class="error-text">{{ classroomStore.error }}</p>
          </div>
        </div>
        
        <div v-if="classroomStore.whiteboardActive" class="whiteboard-area">
          <Whiteboard />
        </div>
      </div>
      
      <div class="classroom-controls">
        <div class="controls-left">
          <el-button 
            :type="classroomStore.isAudioEnabled ? 'primary' : 'danger'"
            circle
            size="large"
            @click="classroomStore.toggleAudio"
          >
            <el-icon v-if="classroomStore.isAudioEnabled"><Microphone /></el-icon>
            <el-icon v-else><MicrophoneOff /></el-icon>
          </el-button>
          
          <el-button 
            :type="classroomStore.isVideoEnabled ? 'primary' : 'danger'"
            circle
            size="large"
            @click="classroomStore.toggleVideo"
          >
            <el-icon v-if="classroomStore.isVideoEnabled"><VideoCamera /></el-icon>
            <el-icon v-else><VideoCameraOff /></el-icon>
          </el-button>
          
          <el-button 
            :type="classroomStore.isScreenSharing ? 'success' : 'primary'"
            circle
            size="large"
            @click="toggleScreenShare"
          >
            <el-icon><Monitor /></el-icon>
          </el-button>
        </div>
        
        <div class="controls-center">
          <el-button 
            type="warning"
            @click="raiseHand"
            :disabled="classroomStore.isHost"
          >
            <el-icon><Hand /></el-icon>
            举手
          </el-button>
          
          <el-button @click="toggleWhiteboard">
            <el-icon><Edit /></el-icon>
            白板
          </el-button>
          
          <el-button type="danger" @click="leaveRoom">
            <el-icon><SwitchButton /></el-icon>
            离开
          </el-button>
        </div>
        
        <div class="controls-right">
          <el-dropdown trigger="click">
            <el-button>
              <el-icon><MoreFilled /></el-icon>
              更多
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item @click="showSettings = true">
                  <el-icon><Setting /></el-icon>
                  设置
                </el-dropdown-item>
                <el-dropdown-item divided @click="toggleFullscreen">
                  <el-icon><FullScreen /></el-icon>
                  全屏
                </el-dropdown-item>
                <el-dropdown-item v-if="classroomStore.isHost" @click="startRecording">
                  <el-icon><VideoCamera /></el-icon>
                  开始录制
                </el-dropdown-item>
                <el-dropdown-item v-if="classroomStore.isHost" @click="endRoom">
                  <el-icon><Close /></el-icon>
                  结束房间
                </el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>
    </div>
    
    <div class="classroom-sidebar" :class="{ 'sidebar-open': showSidebar }">
      <el-tabs v-model="activeTab">
        <el-tab-pane label="聊天" name="chat">
          <div class="chat-container">
            <div class="chat-messages" ref="chatMessagesRef">
              <div 
                v-for="msg in classroomStore.chatMessages" 
                :key="msg.id"
                class="message"
                :class="{ own: msg.sender_id === authStore.user?.id }"
              >
                <div class="message-avatar">
                  {{ msg.sender_name?.charAt(0)?.toUpperCase() }}
                </div>
                <div class="message-content">
                  <div class="message-sender">{{ msg.sender_name }}</div>
                  <div class="message-bubble">{{ msg.content }}</div>
                  <div class="message-time">{{ formatTime(msg.timestamp) }}</div>
                </div>
              </div>
            </div>
            
            <div class="chat-input-area">
              <el-input
                v-model="chatInput"
                placeholder="输入消息..."
                @keyup.enter="sendChatMessage"
              >
                <template #append>
                  <el-button @click="sendChatMessage">
                    <el-icon><Promotion /></el-icon>
                  </el-button>
                </template>
              </el-input>
            </div>
          </div>
        </el-tab-pane>
        
        <el-tab-pane label="参与者" name="participants">
          <div class="participants-list">
            <div 
              v-for="p in classroomStore.participants" 
              :key="p.id"
              class="participant-item"
              :class="{ host: p.role === 'host' }"
            >
              <div class="participant-avatar">
                {{ p.name?.charAt(0)?.toUpperCase() }}
              </div>
              <div class="participant-info">
                <div class="participant-name">
                  {{ p.name }}
                  <el-tag v-if="p.role === 'host'" type="success" size="small">主持人</el-tag>
                </div>
                <div class="participant-status">
                  <el-icon v-if="p.audio_enabled" class="status-icon"><Microphone /></el-icon>
                  <el-icon v-else class="status-icon muted"><MicrophoneOff /></el-icon>
                  <el-icon v-if="p.video_enabled" class="status-icon"><VideoCamera /></el-icon>
                  <el-icon v-else class="status-icon muted"><VideoCameraOff /></el-icon>
                  <el-icon v-if="p.hand_raised" class="status-icon hand-raised"><Hand /></el-icon>
                </div>
              </div>
              
              <div v-if="classroomStore.isHost" class="participant-actions">
                <el-button-group size="small">
                  <el-button @click="muteParticipant(p)">
                    <el-icon><MicrophoneOff /></el-icon>
                  </el-button>
                  <el-button @click="kickParticipant(p)" type="danger">
                    <el-icon><Close /></el-icon>
                  </el-button>
                </el-button-group>
              </div>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
    
    <el-dialog
      v-model="showParticipantsPanel"
      title="参与者列表"
      width="400px"
    >
      <div class="participants-panel">
        <div 
          v-for="p in classroomStore.participants" 
          :key="p.id"
          class="participant-row"
        >
          <div class="participant-avatar">
            {{ p.name?.charAt(0)?.toUpperCase() }}
          </div>
          <div class="participant-info">
            <div class="participant-name">{{ p.name }}</div>
            <div class="participant-role">{{ p.role === 'host' ? '主持人' : '参与者' }}</div>
          </div>
          <div class="participant-status-icons">
            <el-icon v-if="p.audio_enabled"><Microphone /></el-icon>
            <el-icon v-else class="muted"><MicrophoneOff /></el-icon>
            <el-icon v-if="p.video_enabled"><VideoCamera /></el-icon>
            <el-icon v-else class="muted"><VideoCameraOff /></el-icon>
          </div>
        </div>
      </div>
    </el-dialog>
    
    <el-dialog
      v-model="showSettings"
      title="设置"
      width="500px"
    >
      <el-form label-width="100px">
        <el-form-item label="摄像头">
          <el-select v-model="selectedCamera" placeholder="选择摄像头" style="width: 100%">
            <el-option 
              v-for="device in availableDevices?.videoInputs" 
              :key="device.deviceId" 
              :label="device.label || '摄像头 ' + (index + 1)" 
              :value="device.deviceId" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="麦克风">
          <el-select v-model="selectedMic" placeholder="选择麦克风" style="width: 100%">
            <el-option 
              v-for="device in availableDevices?.audioInputs" 
              :key="device.deviceId" 
              :label="device.label || '麦克风 ' + (index + 1)" 
              :value="device.deviceId" 
            />
          </el-select>
        </el-form-item>
        <el-form-item label="视频质量">
          <el-radio-group v-model="videoQuality">
            <el-radio value="low">低清 (360p)</el-radio>
            <el-radio value="medium">标清 (720p)</el-radio>
            <el-radio value="high">高清 (1080p)</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowLeft, User, ChatDotRound, Microphone, MicrophoneOff,
  VideoCamera, VideoCameraOff, Monitor, Hand, Edit,
  SwitchButton, MoreFilled, Setting, FullScreen, Close,
  Promotion
} from '@element-plus/icons-vue'
import dayjs from 'dayjs'
import { useAuthStore } from '@/stores/auth'
import { useClassroomStore } from '@/stores/classroom'
import Whiteboard from '@/components/whiteboard/Whiteboard.vue'

const route = useRoute()
const router = useRouter()
const authStore = useAuthStore()
const classroomStore = useClassroomStore()

const roomId = computed(() => route.params.roomId)

const localVideoRef = ref(null)
const screenVideoRef = ref(null)
const remoteVideoRefs = ref({})
const chatMessagesRef = ref(null)

const showSidebar = ref(true)
const activeTab = ref('chat')
const showParticipantsPanel = ref(false)
const showSettings = ref(false)
const showWhiteboard = ref(false)

const chatInput = ref('')
const selectedCamera = ref('')
const selectedMic = ref('')
const videoQuality = ref('medium')
const availableDevices = ref(null)

const unreadMessages = ref(0)

const remoteVideos = computed(() => classroomStore.remoteStreams)

const getParticipantName = (userId) => {
  const participant = classroomStore.participants.find(p => p.id === userId)
  return participant?.name || '参与者'
}

const isParticipantAudioEnabled = (userId) => {
  const participant = classroomStore.participants.find(p => p.id === userId)
  return participant?.audio_enabled ?? true
}

const isParticipantVideoEnabled = (userId) => {
  const participant = classroomStore.participants.find(p => p.id === userId)
  return participant?.video_enabled ?? true
}

const formatTime = (timestamp) => {
  if (!timestamp) return ''
  return dayjs(timestamp).format('HH:mm')
}

const toggleScreenShare = async () => {
  try {
    await classroomStore.toggleScreenShare()
  } catch (error) {
    ElMessage.error('屏幕共享失败：' + error.message)
  }
}

const raiseHand = () => {
  const participant = classroomStore.participants.find(p => p.id === authStore.user?.id)
  if (participant?.hand_raised) {
    classroomStore.lowerHand()
  } else {
    classroomStore.raiseHand()
  }
}

const toggleWhiteboard = () => {
  classroomStore.whiteboardActive = !classroomStore.whiteboardActive
}

const sendChatMessage = () => {
  if (chatInput.value.trim()) {
    classroomStore.sendChatMessage(chatInput.value)
    chatInput.value = ''
    
    nextTick(() => {
      if (chatMessagesRef.value) {
        chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
      }
    })
  }
}

const leaveRoom = async () => {
  try {
    await ElMessageBox.confirm('确定要离开教室吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    await classroomStore.leaveRoom()
    router.push('/dashboard')
  } catch {
    
  }
}

const endRoom = async () => {
  try {
    await ElMessageBox.confirm('确定要结束教室吗？所有参与者将被移出。', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    classroomStore.endRoom()
    router.push('/dashboard')
  } catch {
    
  }
}

const muteParticipant = (participant) => {
  ElMessage.info('静音参与者：' + participant.name)
}

const kickParticipant = (participant) => {
  ElMessageBox.confirm(
    `确定要将 ${participant.name} 移出教室吗？`,
    '提示',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(() => {
    classroomStore.kickUser(participant.id)
  }).catch(() => {})
}

const toggleFullscreen = () => {
  if (!document.fullscreenElement) {
    document.documentElement.requestFullscreen()
  } else {
    document.exitFullscreen()
  }
}

const startRecording = () => {
  ElMessage.info('开始录制功能正在初始化...')
}

watch(() => classroomStore.chatMessages, () => {
  nextTick(() => {
    if (chatMessagesRef.value) {
      chatMessagesRef.value.scrollTop = chatMessagesRef.value.scrollHeight
    }
  })
}, { deep: true })

onMounted(async () => {
  try {
    await classroomStore.initialize(roomId.value)
    await classroomStore.joinRoom()
    
    if (localVideoRef.value && classroomStore.localStream) {
      localVideoRef.value.srcObject = classroomStore.localStream
    }
    
    if (navigator.mediaDevices && navigator.mediaDevices.enumerateDevices) {
      const devices = await navigator.mediaDevices.enumerateDevices()
      availableDevices.value = {
        videoInputs: devices.filter(d => d.kind === 'videoinput'),
        audioInputs: devices.filter(d => d.kind === 'audioinput'),
        audioOutputs: devices.filter(d => d.kind === 'audiooutput')
      }
    }
  } catch (error) {
    console.error('Failed to join room:', error)
    ElMessage.error('加入教室失败：' + error.message)
  }
})

onUnmounted(() => {
  classroomStore.leaveRoom()
})
</script>

<style scoped>
.classroom-container {
  display: flex;
  height: 100vh;
  background: #1a1a2e;
  overflow: hidden;
}

.classroom-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.classroom-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 24px;
  background: linear-gradient(90deg, #16213e 0%, #1a1a2e 100%);
  border-bottom: 1px solid #2d3748;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.room-title {
  font-size: 18px;
  font-weight: 600;
  color: #fff;
  margin: 0;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.participants-info {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #a0aec0;
  font-size: 14px;
}

.classroom-body {
  flex: 1;
  display: flex;
  padding: 16px;
  gap: 16px;
  overflow: hidden;
}

.video-grid {
  flex: 1;
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 16px;
  overflow-y: auto;
  align-content: start;
}

.video-item {
  position: relative;
  background: #16213e;
  border-radius: 12px;
  overflow: hidden;
  aspect-ratio: 16/9;
  min-height: 180px;
  border: 2px solid transparent;
  transition: border-color 0.3s;
}

.video-item:hover {
  border-color: #409eff;
}

.local-video {
  border-color: #67c23a;
}

.video-minimized {
  position: absolute;
  bottom: 80px;
  right: 24px;
  width: 200px;
  height: 150px;
  z-index: 100;
  aspect-ratio: auto;
}

.screen-share {
  grid-column: 1 / -1;
  aspect-ratio: 16/9;
}

.video-element {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.video-overlay {
  position: absolute;
  bottom: 0;
  left: 0;
  right: 0;
  padding: 12px 16px;
  background: linear-gradient(transparent, rgba(0, 0, 0, 0.8));
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.user-name {
  color: #fff;
  font-size: 14px;
  font-weight: 500;
}

.media-status {
  display: flex;
  gap: 8px;
}

.muted {
  color: #f56c6c;
}

.hand-raised {
  color: #e6a23c;
  animation: pulse 1s infinite;
}

@keyframes pulse {
  0%, 100% { opacity: 1; }
  50% { opacity: 0.5; }
}

.video-placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #a0aec0;
  grid-column: 1 / -1;
  aspect-ratio: 16/9;
}

.placeholder-icon {
  font-size: 64px;
  margin-bottom: 16px;
  opacity: 0.5;
}

.placeholder-text {
  font-size: 16px;
}

.error-text {
  color: #f56c6c;
  margin-top: 8px;
}

.whiteboard-area {
  flex: 0 0 40%;
  min-width: 400px;
  background: #fff;
  border-radius: 12px;
  overflow: hidden;
}

.classroom-controls {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  background: linear-gradient(90deg, #16213e 0%, #1a1a2e 100%);
  border-top: 1px solid #2d3748;
}

.controls-left,
.controls-center,
.controls-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.classroom-sidebar {
  width: 0;
  background: #16213e;
  border-left: 1px solid #2d3748;
  display: flex;
  flex-direction: column;
  transition: width 0.3s;
  overflow: hidden;
}

.sidebar-open .classroom-sidebar,
.classroom-sidebar.sidebar-open {
  width: 320px;
}

.chat-container {
  display: flex;
  flex-direction: column;
  height: calc(100vh - 140px);
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
}

.message {
  display: flex;
  margin-bottom: 16px;
  gap: 10px;
}

.message.own {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  background: linear-gradient(135deg, #409eff 0%, #667eea 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 14px;
  font-weight: bold;
  flex-shrink: 0;
}

.message-content {
  max-width: 70%;
}

.message-sender {
  font-size: 12px;
  color: #a0aec0;
  margin-bottom: 4px;
}

.message-bubble {
  padding: 10px 14px;
  background: #2d3748;
  border-radius: 12px;
  color: #e2e8f0;
  word-break: break-word;
}

.message.own .message-bubble {
  background: linear-gradient(135deg, #409eff 0%, #667eea 100%);
  color: #fff;
}

.message-time {
  font-size: 11px;
  color: #718096;
  margin-top: 4px;
}

.chat-input-area {
  padding: 16px;
  border-top: 1px solid #2d3748;
}

.participants-list,
.participants-panel {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 16px;
  height: calc(100vh - 140px);
  overflow-y: auto;
}

.participant-item,
.participant-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  background: #2d3748;
  border-radius: 8px;
}

.participant-item.host {
  background: rgba(103, 194, 58, 0.1);
  border: 1px solid rgba(103, 194, 58, 0.3);
}

.participant-avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: linear-gradient(135deg, #409eff 0%, #667eea 100%);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  font-size: 16px;
  font-weight: bold;
  flex-shrink: 0;
}

.participant-info {
  flex: 1;
  min-width: 0;
}

.participant-name {
  font-size: 14px;
  font-weight: 500;
  color: #e2e8f0;
  margin-bottom: 4px;
  display: flex;
  align-items: center;
  gap: 8px;
}

.participant-role,
.participant-status {
  font-size: 12px;
  color: #a0aec0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-icon {
  font-size: 14px;
}

.participant-actions {
  opacity: 0;
  transition: opacity 0.3s;
}

.participant-item:hover .participant-actions {
  opacity: 1;
}

.participant-status-icons {
  display: flex;
  gap: 8px;
  color: #a0aec0;
}

:deep(.el-tabs__header) {
  border-bottom: 1px solid #2d3748;
  margin: 0;
}

:deep(.el-tabs__item) {
  color: #a0aec0;
}

:deep(.el-tabs__item.is-active) {
  color: #409eff;
}

:deep(.el-tabs__active-bar) {
  background: #409eff;
}

:deep(.el-tabs__content) {
  height: 100%;
  overflow: hidden;
}

:deep(.el-tab-pane) {
  height: 100%;
}
</style>
