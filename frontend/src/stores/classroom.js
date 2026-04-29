import { defineStore } from 'pinia'
import { ref, computed, reactive } from 'vue'
import { useAuthStore } from './auth'
import { WebSocketService } from '@/services/websocket'
import { WebRTCService } from '@/services/webrtc'

export const useClassroomStore = defineStore('classroom', () => {
  const authStore = useAuthStore()
  
  const roomId = ref(null)
  const roomName = ref('')
  const roomStatus = ref('')
  const isHost = ref(false)
  
  const localStream = ref(null)
  const screenStream = ref(null)
  const remoteStreams = ref(new Map())
  const peers = ref(new Map())
  
  const participants = ref([])
  const chatMessages = ref([])
  const raisedHands = ref([])
  
  const whiteboardActive = ref(true)
  const whiteboardLocked = ref(false)
  const currentWhiteboardPage = ref(1)
  
  const isAudioEnabled = ref(true)
  const isVideoEnabled = ref(true)
  const isScreenSharing = ref(false)
  const isRecording = ref(false)
  
  const wsService = ref(null)
  const webrtcService = ref(null)
  
  const isConnected = ref(false)
  const isJoining = ref(false)
  const error = ref(null)
  
  const participantCount = computed(() => participants.value.length)
  const remoteParticipantCount = computed(() => participants.value.filter(p => p.id !== authStore.user?.id).length)
  
  const initialize = async (roomIdVal) => {
    roomId.value = roomIdVal
    isJoining.value = true
    error.value = null
    
    try {
      wsService.value = new WebSocketService(`/ws/room/${roomIdVal}/`)
      webrtcService.value = new WebRTCService(handleSignalingMessage)
      
      setupWebSocketListeners()
      
      await wsService.value.connect()
      
    } catch (err) {
      error.value = err.message || '加入房间失败'
      isJoining.value = false
      throw err
    }
  }
  
  const setupWebSocketListeners = () => {
    if (!wsService.value) return
    
    wsService.value.on('room_state', handleRoomState)
    wsService.value.on('user_joined', handleUserJoined)
    wsService.value.on('user_left', handleUserLeft)
    wsService.value.on('offer', handleOffer)
    wsService.value.on('answer', handleAnswer)
    wsService.value.on('ice_candidate', handleIceCandidate)
    wsService.value.on('user_mute_audio', handleUserMuteAudio)
    wsService.value.on('user_mute_video', handleUserMuteVideo)
    wsService.value.on('user_screen_share', handleUserScreenShare)
    wsService.value.on('user_raise_hand', handleUserRaiseHand)
    wsService.value.on('user_lower_hand', handleUserLowerHand)
    wsService.value.on('chat_message', handleChatMessage)
    wsService.value.on('whiteboard_action', handleWhiteboardAction)
    wsService.value.on('mute_all', handleMuteAll)
    wsService.value.on('room_locked', handleRoomLocked)
    wsService.value.on('room_ended', handleRoomEnded)
    wsService.value.on('sync_state', handleSyncState)
    wsService.value.on('error', handleWebSocketError)
    wsService.value.on('connected', handleConnected)
    wsService.value.on('disconnected', handleDisconnected)
  }
  
  const handleSignalingMessage = (message) => {
    if (!wsService.value) return
    wsService.value.send(message)
  }
  
  const handleRoomState = (data) => {
    roomName.value = data.room_name
    roomStatus.value = data.status
    participants.value = data.participants || []
    isHost.value = data.teacher?.id === authStore.user?.id
    isConnected.value = true
    isJoining.value = false
  }
  
  const handleUserJoined = (data) => {
    const exists = participants.value.find(p => p.id === data.user_id)
    if (!exists) {
      participants.value.push({
        id: data.user_id,
        name: data.user_name,
        audio_enabled: true,
        video_enabled: true,
        screen_sharing: false,
        hand_raised: false,
        role: 'participant'
      })
    }
  }
  
  const handleUserLeft = (data) => {
    participants.value = participants.value.filter(p => p.id !== data.user_id)
    remoteStreams.value.delete(data.user_id)
    peers.value.delete(data.user_id)
  }
  
  const handleOffer = async (data) => {
    if (!webrtcService.value) return
    
    const peerId = data.from_user_id
    const existingPeer = peers.value.get(peerId)
    
    if (!existingPeer) {
      const peer = await webrtcService.value.createPeer(peerId, false)
      peers.value.set(peerId, peer)
    }
    
    await webrtcService.value.handleOffer(peerId, data.offer)
  }
  
  const handleAnswer = async (data) => {
    if (!webrtcService.value) return
    await webrtcService.value.handleAnswer(data.from_user_id, data.answer)
  }
  
  const handleIceCandidate = async (data) => {
    if (!webrtcService.value) return
    await webrtcService.value.handleIceCandidate(data.from_user_id, data.candidate)
  }
  
  const handleUserMuteAudio = (data) => {
    const participant = participants.value.find(p => p.id === data.user_id)
    if (participant) {
      participant.audio_enabled = !data.muted
    }
  }
  
  const handleUserMuteVideo = (data) => {
    const participant = participants.value.find(p => p.id === data.user_id)
    if (participant) {
      participant.video_enabled = !data.muted
    }
  }
  
  const handleUserScreenShare = (data) => {
    const participant = participants.value.find(p => p.id === data.user_id)
    if (participant) {
      participant.screen_sharing = data.sharing
    }
  }
  
  const handleUserRaiseHand = (data) => {
    const participant = participants.value.find(p => p.id === data.user_id)
    if (participant) {
      participant.hand_raised = true
    }
    if (!raisedHands.value.includes(data.user_id)) {
      raisedHands.value.push(data.user_id)
    }
  }
  
  const handleUserLowerHand = (data) => {
    const participant = participants.value.find(p => p.id === data.user_id)
    if (participant) {
      participant.hand_raised = false
    }
    raisedHands.value = raisedHands.value.filter(id => id !== data.user_id)
  }
  
  const handleChatMessage = (data) => {
    chatMessages.value.push({
      id: data.id,
      sender_id: data.sender_id,
      sender_name: data.sender_name,
      content: data.content,
      message_type: data.message_type,
      timestamp: data.timestamp
    })
  }
  
  const handleWhiteboardAction = (data) => {
    
  }
  
  const handleMuteAll = (data) => {
    if (data.mute && authStore.user?.id !== participants.value.find(p => p.role === 'host')?.id) {
      isAudioEnabled.value = false
    }
  }
  
  const handleRoomLocked = (data) => {
    whiteboardLocked.value = data.locked
  }
  
  const handleRoomEnded = () => {
    leaveRoom()
  }
  
  const handleSyncState = (data) => {
    participants.value = data.participants || []
  }
  
  const handleWebSocketError = (data) => {
    error.value = data.message
  }
  
  const handleConnected = () => {
    isConnected.value = true
  }
  
  const handleDisconnected = () => {
    isConnected.value = false
  }
  
  const joinRoom = async () => {
    try {
      localStream.value = await webrtcService.value.getUserMedia({
        audio: true,
        video: true
      })
      
      for (const participant of participants.value) {
        if (participant.id !== authStore.user?.id) {
          const peer = await webrtcService.value.createPeer(participant.id, true)
          peers.value.set(participant.id, peer)
          
          webrtcService.value.addTracksToPeer(peer, localStream.value)
          
          const offer = await webrtcService.value.createOffer(peer)
          if (wsService.value) {
            wsService.value.send({
              type: 'offer',
              target_user_id: participant.id,
              offer: offer
            })
          }
        }
      }
    } catch (err) {
      error.value = err.message || '获取媒体设备失败'
      throw err
    }
  }
  
  const leaveRoom = async () => {
    if (localStream.value) {
      localStream.value.getTracks().forEach(track => track.stop())
      localStream.value = null
    }
    
    if (screenStream.value) {
      screenStream.value.getTracks().forEach(track => track.stop())
      screenStream.value = null
    }
    
    peers.value.forEach(peer => {
      if (peer.close) peer.close()
    })
    peers.value.clear()
    remoteStreams.value.clear()
    
    if (wsService.value) {
      wsService.value.disconnect()
      wsService.value = null
    }
    
    roomId.value = null
    roomName.value = ''
    participants.value = []
    chatMessages.value = []
    raisedHands.value = []
    isConnected.value = false
    isAudioEnabled.value = true
    isVideoEnabled.value = true
    isScreenSharing.value = false
    isRecording.value = false
  }
  
  const toggleAudio = () => {
    if (localStream.value) {
      const audioTracks = localStream.value.getAudioTracks()
      audioTracks.forEach(track => {
        track.enabled = !track.enabled
      })
      isAudioEnabled.value = !isAudioEnabled.value
      
      if (wsService.value) {
        wsService.value.send({
          type: 'mute_audio',
          muted: !isAudioEnabled.value
        })
      }
    }
  }
  
  const toggleVideo = () => {
    if (localStream.value) {
      const videoTracks = localStream.value.getVideoTracks()
      videoTracks.forEach(track => {
        track.enabled = !track.enabled
      })
      isVideoEnabled.value = !isVideoEnabled.value
      
      if (wsService.value) {
        wsService.value.send({
          type: 'mute_video',
          muted: !isVideoEnabled.value
        })
      }
    }
  }
  
  const toggleScreenShare = async () => {
    if (isScreenSharing.value) {
      if (screenStream.value) {
        screenStream.value.getTracks().forEach(track => track.stop())
        screenStream.value = null
      }
      isScreenSharing.value = false
    } else {
      try {
        screenStream.value = await navigator.mediaDevices.getDisplayMedia({
          video: true,
          audio: true
        })
        
        screenStream.value.getVideoTracks()[0].onended = () => {
          toggleScreenShare()
        }
        
        isScreenSharing.value = true
        
        peers.value.forEach((peer, userId) => {
          if (screenStream.value) {
            webrtcService.value.addTracksToPeer(peer, screenStream.value, 'screen')
          }
        })
        
      } catch (err) {
        console.error('Screen share error:', err)
        throw err
      }
    }
    
    if (wsService.value) {
      wsService.value.send({
        type: 'toggle_screen',
        sharing: isScreenSharing.value
      })
    }
  }
  
  const raiseHand = () => {
    if (wsService.value) {
      wsService.value.send({ type: 'raise_hand' })
    }
  }
  
  const lowerHand = () => {
    if (wsService.value) {
      wsService.value.send({ type: 'lower_hand' })
    }
  }
  
  const sendChatMessage = (content) => {
    if (wsService.value && content.trim()) {
      wsService.value.send({
        type: 'chat_message',
        content: content.trim()
      })
    }
  }
  
  const kickUser = (userId, reason = '') => {
    if (wsService.value && isHost.value) {
      wsService.value.send({
        type: 'kick_user',
        user_id: userId,
        reason
      })
    }
  }
  
  const muteAll = (mute = true) => {
    if (wsService.value && isHost.value) {
      wsService.value.send({
        type: 'mute_all',
        mute
      })
    }
  }
  
  const endRoom = () => {
    if (wsService.value && isHost.value) {
      wsService.value.send({ type: 'end_room' })
    }
  }
  
  return {
    roomId,
    roomName,
    roomStatus,
    isHost,
    localStream,
    screenStream,
    remoteStreams,
    peers,
    participants,
    chatMessages,
    raisedHands,
    whiteboardActive,
    whiteboardLocked,
    currentWhiteboardPage,
    isAudioEnabled,
    isVideoEnabled,
    isScreenSharing,
    isRecording,
    isConnected,
    isJoining,
    error,
    participantCount,
    remoteParticipantCount,
    initialize,
    joinRoom,
    leaveRoom,
    toggleAudio,
    toggleVideo,
    toggleScreenShare,
    raiseHand,
    lowerHand,
    sendChatMessage,
    kickUser,
    muteAll,
    endRoom
  }
})
