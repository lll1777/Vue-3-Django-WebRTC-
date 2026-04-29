import { ref, reactive } from 'vue'

export class WebRTCService {
  constructor(signalingCallback) {
    this.signalingCallback = signalingCallback
    
    this.peers = reactive(new Map())
    this.localStream = ref(null)
    this.localScreenStream = ref(null)
    this.remoteStreams = reactive(new Map())
    this.remoteScreenStreams = reactive(new Map())
    
    this.peerStates = reactive(new Map())
    this.connectionState = ref('disconnected')
    this.statsInterval = null
    
    this.iceServers = [
      { urls: 'stun:stun.l.google.com:19302' },
      { urls: 'stun:stun1.l.google.com:19302' },
      { urls: 'stun:stun2.l.google.com:19302' }
    ]
    
    this._isInitialized = false
    this._cleanupCallbacks = []
  }

  getRTCPeerConnectionConfig() {
    return {
      iceServers: this.iceServers,
      iceTransportPolicy: 'all',
      bundlePolicy: 'max-bundle',
      rtcpMuxPolicy: 'require',
      iceCandidatePoolSize: 2
    }
  }

  async initializeLocalMedia(constraints = { audio: true, video: true }) {
    console.log('Initializing local media...')
    
    try {
      if (this.localStream.value) {
        this.stopStream(this.localStream.value)
      }
      
      const stream = await navigator.mediaDevices.getUserMedia(constraints)
      this.localStream.value = stream
      
      stream.getTracks().forEach(track => {
        track.onended = () => {
          console.log(`Local track ${track.kind} ended`)
        }
        track.onmute = () => {
          console.log(`Local track ${track.kind} muted`)
        }
        track.onunmute = () => {
          console.log(`Local track ${track.kind} unmuted`)
        }
      })
      
      console.log('Local media initialized:', stream.getTracks().map(t => t.kind).join(', '))
      return stream
    } catch (error) {
      console.error('Failed to initialize local media:', error)
      throw error
    }
  }

  async initializeScreenShare(constraints = { video: true, audio: true }) {
    console.log('Initializing screen share...')
    
    try {
      if (this.localScreenStream.value) {
        this.stopScreenShare()
      }
      
      const stream = await navigator.mediaDevices.getDisplayMedia(constraints)
      this.localScreenStream.value = stream
      
      stream.getTracks().forEach(track => {
        track.onended = () => {
          console.log('Screen share track ended')
          this.stopScreenShare()
        }
      })
      
      console.log('Screen share initialized')
      return stream
    } catch (error) {
      console.error('Failed to initialize screen share:', error)
      throw error
    }
  }

  async createPeer(peerId, isInitiator = false) {
    console.log(`Creating peer connection for: ${peerId}, initiator: ${isInitiator}`)
    
    const existingPeer = this.peers.get(peerId)
    if (existingPeer && existingPeer.connectionState !== 'closed') {
      console.log(`Reusing existing peer for ${peerId}`)
      return existingPeer
    }
    
    if (existingPeer) {
      this._cleanupPeer(peerId)
    }
    
    const peer = new RTCPeerConnection(this.getRTCPeerConnectionConfig())
    
    this.peerStates.set(peerId, {
      peerId,
      isInitiator,
      created: Date.now(),
      iceGatheringState: 'new',
      iceConnectionState: 'new',
      connectionState: 'new',
      signalState: 'stable',
      reconnectAttempts: 0
    })
    
    peer.onicegatheringstatechange = () => {
      const state = this.peerStates.get(peerId)
      if (state) {
        state.iceGatheringState = peer.iceGatheringState
      }
      console.log(`ICE gathering state for ${peerId}:`, peer.iceGatheringState)
    }
    
    peer.onicecandidate = (event) => {
      if (event.candidate) {
        this.signalingCallback({
          type: 'ice_candidate',
          target_user_id: peerId,
          candidate: event.candidate
        })
      } else {
        console.log(`ICE gathering complete for ${peerId}`)
      }
    }
    
    peer.onicecandidateerror = (event) => {
      console.error(`ICE candidate error for ${peerId}:`, event)
    }
    
    peer.oniceconnectionstatechange = () => {
      const state = this.peerStates.get(peerId)
      if (state) {
        state.iceConnectionState = peer.iceConnectionState
      }
      
      console.log(`ICE connection state for ${peerId}:`, peer.iceConnectionState)
      
      switch (peer.iceConnectionState) {
        case 'checking':
          break
        case 'connected':
        case 'completed':
          break
        case 'failed':
          console.warn(`ICE connection failed for ${peerId}, attempting restart...`)
          this._handleIceFailure(peerId, peer)
          break
        case 'disconnected':
          console.warn(`ICE connection disconnected for ${peerId}`)
          break
        case 'closed':
          break
      }
    }
    
    peer.onconnectionstatechange = () => {
      const state = this.peerStates.get(peerId)
      if (state) {
        state.connectionState = peer.connectionState
      }
      
      console.log(`Connection state for ${peerId}:`, peer.connectionState)
      
      this._updateOverallConnectionState()
      
      if (peer.connectionState === 'failed') {
        console.error(`Peer connection ${peerId} failed`)
        this._handleConnectionFailure(peerId, peer)
      }
    }
    
    peer.onsignalingstatechange = () => {
      const state = this.peerStates.get(peerId)
      if (state) {
        state.signalState = peer.signalingState
      }
      console.log(`Signaling state for ${peerId}:`, peer.signalingState)
    }
    
    peer.ontrack = (event) => {
      console.log(`Received track for ${peerId}:`, event.track.kind)
      
      const [remoteStream] = event.streams
      if (!remoteStream) {
        console.warn(`No stream received for track from ${peerId}`)
        return
      }
      
      const isScreenShare = this._isScreenShareStream(remoteStream, event.track)
      
      if (isScreenShare) {
        this.remoteScreenStreams.set(peerId, remoteStream)
      } else {
        this.remoteStreams.set(peerId, remoteStream)
      }
      
      event.track.onended = () => {
        console.log(`Remote track ended for ${peerId}`)
        this._checkAndCleanupStream(peerId, isScreenShare)
      }
      
      event.track.onmute = () => {
        console.log(`Remote track muted for ${peerId}`)
      }
      
      event.track.onunmute = () => {
        console.log(`Remote track unmuted for ${peerId}`)
      }
    }
    
    peer.onremovetrack = (event) => {
      console.log(`Track removed for ${peerId}`)
    }
    
    peer.ondatachannel = (event) => {
      console.log(`Data channel received for ${peerId}`)
    }
    
    if (this.localStream.value) {
      this._addStreamTracksToPeer(peer, this.localStream.value, 'camera')
    }
    
    if (this.localScreenStream.value) {
      this._addStreamTracksToPeer(peer, this.localScreenStream.value, 'screen')
    }
    
    this.peers.set(peerId, peer)
    
    console.log(`Peer connection created for ${peerId}`)
    return peer
  }

  _isScreenShareStream(stream, track) {
    if (track.label && track.label.toLowerCase().includes('screen')) {
      return true
    }
    if (track.label && track.label.toLowerCase().includes('display')) {
      return true
    }
    if (stream.id && stream.id.toLowerCase().includes('screen')) {
      return true
    }
    return false
  }

  _addStreamTracksToPeer(peer, stream, streamType) {
    if (!peer || !stream) return
    
    stream.getTracks().forEach(track => {
      const existingSender = peer.getSenders().find(s => 
        s.track && s.track.kind === track.kind
      )
      
      if (existingSender) {
        console.log(`Replacing existing ${track.kind} track with ${streamType} track`)
        existingSender.replaceTrack(track).catch(err => {
          console.error('Failed to replace track:', err)
        })
      } else {
        console.log(`Adding ${track.kind} track (${streamType}) to peer`)
        peer.addTrack(track, stream)
      }
    })
  }

  _checkAndCleanupStream(peerId, isScreenShare) {
    const peer = this.peers.get(peerId)
    if (!peer) return
    
    const receivers = peer.getReceivers()
    const activeTracks = receivers.filter(r => 
      r.track && r.track.readyState !== 'ended'
    )
    
    if (activeTracks.length === 0) {
      console.log(`No active tracks for ${peerId}, cleaning up stream`)
      if (isScreenShare) {
        this.remoteScreenStreams.delete(peerId)
      } else {
        this.remoteStreams.delete(peerId)
      }
    }
  }

  _updateOverallConnectionState() {
    const states = Array.from(this.peerStates.values())
    
    if (states.length === 0) {
      this.connectionState.value = 'disconnected'
      return
    }
    
    const allConnected = states.every(s => 
      s.connectionState === 'connected' || 
      s.connectionState === 'completed'
    )
    
    const anyConnected = states.some(s => 
      s.connectionState === 'connected' || 
      s.connectionState === 'completed'
    )
    
    const anyFailed = states.some(s => s.connectionState === 'failed')
    const anyChecking = states.some(s => s.connectionState === 'connecting' || s.connectionState === 'checking')
    
    if (allConnected) {
      this.connectionState.value = 'connected'
    } else if (anyChecking) {
      this.connectionState.value = 'connecting'
    } else if (anyConnected) {
      this.connectionState.value = 'partially_connected'
    } else if (anyFailed) {
      this.connectionState.value = 'failed'
    } else {
      this.connectionState.value = 'disconnected'
    }
  }

  async _handleIceFailure(peerId, peer) {
    const state = this.peerStates.get(peerId)
    if (!state) return
    
    state.reconnectAttempts++
    
    if (state.reconnectAttempts > 3) {
      console.error(`Max ICE restart attempts reached for ${peerId}`)
      return
    }
    
    console.log(`Attempting ICE restart for ${peerId} (attempt ${state.reconnectAttempts})`)
    
    try {
      await peer.restartIce()
      
      if (peer.localDescription) {
        const offer = await peer.createOffer({ 
          iceRestart: true,
          offerToReceiveAudio: true,
          offerToReceiveVideo: true
        })
        await peer.setLocalDescription(offer)
        
        this.signalingCallback({
          type: 'offer',
          target_user_id: peerId,
          offer: offer,
          isReconnect: true
        })
      }
    } catch (error) {
      console.error(`ICE restart failed for ${peerId}:`, error)
    }
  }

  _handleConnectionFailure(peerId, peer) {
    console.error(`Peer connection ${peerId} failed, considering cleanup`)
  }

  async createOffer(peer) {
    try {
      const offer = await peer.createOffer({
        offerToReceiveAudio: true,
        offerToReceiveVideo: true
      })
      await peer.setLocalDescription(offer)
      return offer
    } catch (error) {
      console.error('createOffer error:', error)
      throw error
    }
  }

  async handleOffer(peerId, offer, isReconnect = false) {
    console.log(`Handling ${isReconnect ? 'reconnect ' : ''}offer from ${peerId}`)
    
    let peer = this.peers.get(peerId)
    if (!peer || peer.connectionState === 'closed') {
      peer = await this.createPeer(peerId, false)
    }
    
    try {
      if (isReconnect && peer.signalingState === 'stable') {
        peer.restartIce()
      }
      
      await peer.setRemoteDescription(new RTCSessionDescription(offer))
      const answer = await peer.createAnswer()
      await peer.setLocalDescription(answer)
      
      this.signalingCallback({
        type: 'answer',
        target_user_id: peerId,
        answer: answer
      })
      
      return answer
    } catch (error) {
      console.error('handleOffer error:', error)
      throw error
    }
  }

  async handleAnswer(peerId, answer) {
    const peer = this.peers.get(peerId)
    if (!peer) {
      console.warn(`Peer ${peerId} not found for answer`)
      return
    }
    
    try {
      if (peer.signalingState === 'have-local-offer') {
        await peer.setRemoteDescription(new RTCSessionDescription(answer))
        console.log(`Answer set for ${peerId}`)
      } else {
        console.warn(`Unexpected signaling state ${peer.signalingState} when handling answer for ${peerId}`)
      }
    } catch (error) {
      console.error('handleAnswer error:', error)
      throw error
    }
  }

  async handleIceCandidate(peerId, candidate) {
    const peer = this.peers.get(peerId)
    if (!peer) {
      console.warn(`Peer ${peerId} not found for ICE candidate`)
      return
    }
    
    try {
      if (candidate && peer.remoteDescription) {
        await peer.addIceCandidate(new RTCIceCandidate(candidate))
      }
    } catch (error) {
      console.error('handleIceCandidate error:', error)
    }
  }

  addLocalTracksToAllPeers(stream, streamType = 'camera') {
    if (!stream) return
    
    this.peers.forEach((peer, peerId) => {
      if (peer.connectionState !== 'closed') {
        this._addStreamTracksToPeer(peer, stream, streamType)
      }
    })
  }

  removeLocalTracksFromAllPeers(stream) {
    if (!stream) return
    
    this.peers.forEach((peer, peerId) => {
      if (peer.connectionState !== 'closed') {
        const senders = peer.getSenders()
        stream.getTracks().forEach(track => {
          const sender = senders.find(s => s.track === track)
          if (sender) {
            console.log(`Removing track from peer ${peerId}`)
            try {
              peer.removeTrack(sender)
            } catch (err) {
              console.error('Failed to remove track:', err)
            }
          }
        })
      }
    })
  }

  stopStream(stream) {
    if (!stream) return
    
    console.log('Stopping stream:', stream.id)
    
    stream.getTracks().forEach(track => {
      console.log(`Stopping track: ${track.kind}`)
      track.stop()
      track.onended = null
      track.onmute = null
      track.onunmute = null
    })
  }

  stopScreenShare() {
    console.log('Stopping screen share')
    
    if (this.localScreenStream.value) {
      this.removeLocalTracksFromAllPeers(this.localScreenStream.value)
      this.stopStream(this.localScreenStream.value)
      this.localScreenStream.value = null
    }
  }

  _cleanupPeer(peerId) {
    console.log(`Cleaning up peer: ${peerId}`)
    
    const peer = this.peers.get(peerId)
    if (peer) {
      try {
        peer.onicecandidate = null
        peer.oniceconnectionstatechange = null
        peer.onconnectionstatechange = null
        peer.ontrack = null
        peer.onsignalingstatechange = null
        peer.onremovetrack = null
        
        const senders = peer.getSenders()
        senders.forEach(sender => {
          try {
            if (sender.track) {
              sender.track.stop()
            }
            peer.removeTrack(sender)
          } catch (err) {
            console.error('Error cleaning up sender:', err)
          }
        })
        
        peer.close()
      } catch (err) {
        console.error('Error closing peer:', err)
      }
      
      this.peers.delete(peerId)
    }
    
    this.remoteStreams.delete(peerId)
    this.remoteScreenStreams.delete(peerId)
    this.peerStates.delete(peerId)
  }

  closePeer(peerId) {
    console.log(`Closing peer: ${peerId}`)
    this._cleanupPeer(peerId)
    this._updateOverallConnectionState()
  }

  closeAllPeers() {
    console.log('Closing all peers')
    
    const peerIds = Array.from(this.peers.keys())
    peerIds.forEach(peerId => {
      this._cleanupPeer(peerId)
    })
    
    this.peers.clear()
    this.remoteStreams.clear()
    this.remoteScreenStreams.clear()
    this.peerStates.clear()
    
    this._updateOverallConnectionState()
  }

  leaveRoom() {
    console.log('Leaving room - complete cleanup')
    
    this.closeAllPeers()
    
    if (this.localStream.value) {
      this.stopStream(this.localStream.value)
      this.localStream.value = null
    }
    
    this.stopScreenShare()
    
    if (this.statsInterval) {
      clearInterval(this.statsInterval)
      this.statsInterval = null
    }
    
    this._cleanupCallbacks.forEach(callback => {
      try {
        callback()
      } catch (err) {
        console.error('Cleanup callback error:', err)
      }
    })
    this._cleanupCallbacks = []
    
    this.connectionState.value = 'disconnected'
    
    console.log('Room leave complete - all resources cleaned up')
  }

  toggleAudio(stream, enabled) {
    if (!stream) return
    stream.getAudioTracks().forEach(track => {
      track.enabled = enabled
    })
  }

  toggleVideo(stream, enabled) {
    if (!stream) return
    stream.getVideoTracks().forEach(track => {
      track.enabled = enabled
    })
  }

  startStatsMonitoring(interval = 5000) {
    if (this.statsInterval) {
      clearInterval(this.statsInterval)
    }
    
    this.statsInterval = setInterval(async () => {
      const stats = await this.getAllPeersStats()
      this.emit('stats', stats)
    }, interval)
  }

  stopStatsMonitoring() {
    if (this.statsInterval) {
      clearInterval(this.statsInterval)
      this.statsInterval = null
    }
  }

  async enumerateDevices() {
    try {
      const devices = await navigator.mediaDevices.enumerateDevices()
      return {
        videoInputs: devices.filter(d => d.kind === 'videoinput'),
        audioInputs: devices.filter(d => d.kind === 'audioinput'),
        audioOutputs: devices.filter(d => d.kind === 'audiooutput')
      }
    } catch (error) {
      console.error('enumerateDevices error:', error)
      return { videoInputs: [], audioInputs: [], audioOutputs: [] }
    }
  }

  getPeerStats(peerId) {
    const peer = this.peers.get(peerId)
    if (!peer) return null
    return peer.getStats()
  }

  async getAllPeersStats() {
    const allStats = {}
    for (const [peerId, peer] of this.peers) {
      try {
        const report = await peer.getStats()
        const stats = {}
        
        report.forEach(item => {
          if (item.type === 'inbound-rtp' && item.kind === 'video') {
            stats.videoInbound = {
              bytesReceived: item.bytesReceived,
              packetsReceived: item.packetsReceived,
              packetsLost: item.packetsLost,
              framesReceived: item.framesReceived,
              frameWidth: item.frameWidth,
              frameHeight: item.frameHeight,
              framesPerSecond: item.framesPerSecond,
              jitter: item.jitter
            }
          } else if (item.type === 'inbound-rtp' && item.kind === 'audio') {
            stats.audioInbound = {
              bytesReceived: item.bytesReceived,
              packetsReceived: item.packetsReceived,
              packetsLost: item.packetsLost,
              jitter: item.jitter
            }
          } else if (item.type === 'outbound-rtp' && item.kind === 'video') {
            stats.videoOutbound = {
              bytesSent: item.bytesSent,
              packetsSent: item.packetsSent,
              frameWidth: item.frameWidth,
              frameHeight: item.frameHeight,
              framesPerSecond: item.framesPerSecond,
              qualityLimitationReason: item.qualityLimitationReason
            }
          } else if (item.type === 'outbound-rtp' && item.kind === 'audio') {
            stats.audioOutbound = {
              bytesSent: item.bytesSent,
              packetsSent: item.packetsSent
            }
          } else if (item.type === 'candidate-pair' && item.state === 'succeeded') {
            stats.connection = {
              bytesSent: item.bytesSent,
              bytesReceived: item.bytesReceived,
              packetsSent: item.packetsSent,
              packetsReceived: item.packetsReceived,
              localCandidateId: item.localCandidateId,
              remoteCandidateId: item.remoteCandidateId
            }
          }
        })
        
        allStats[peerId] = stats
      } catch (error) {
        console.error(`Failed to get stats for peer ${peerId}:`, error)
      }
    }
    return allStats
  }

  getDiagnostics() {
    return {
      connectionState: this.connectionState.value,
      peerCount: this.peers.size,
      peerStates: Object.fromEntries(this.peerStates),
      hasLocalStream: !!this.localStream.value,
      hasScreenShare: !!this.localScreenStream.value,
      remoteStreamCount: this.remoteStreams.size,
      remoteScreenCount: this.remoteScreenStreams.size
    }
  }

  on(event, handler) {
    if (!this._eventHandlers) {
      this._eventHandlers = new Map()
    }
    if (!this._eventHandlers.has(event)) {
      this._eventHandlers.set(event, [])
    }
    this._eventHandlers.get(event).push(handler)
  }

  off(event, handler) {
    if (!this._eventHandlers) return
    const handlers = this._eventHandlers.get(event)
    if (handlers) {
      const index = handlers.indexOf(handler)
      if (index > -1) {
        handlers.splice(index, 1)
      }
    }
  }

  emit(event, data) {
    if (!this._eventHandlers) return
    const handlers = this._eventHandlers.get(event)
    if (handlers) {
      handlers.forEach(handler => {
        try {
          handler(data)
        } catch (error) {
          console.error(`Event handler error for ${event}:`, error)
        }
      })
    }
  }

  addCleanupCallback(callback) {
    this._cleanupCallbacks.push(callback)
  }
}

export default WebRTCService
