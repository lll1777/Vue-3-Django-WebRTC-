import { ref } from 'vue'

export class WebRTCService {
  constructor(signalingCallback) {
    this.signalingCallback = signalingCallback
    this.peers = ref(new Map())
    this.localStream = ref(null)
    this.remoteStreams = ref(new Map())
    this.iceServers = [
      { urls: 'stun:stun.l.google.com:19302' },
      { urls: 'stun:stun1.l.google.com:19302' },
      { urls: 'stun:stun2.l.google.com:19302' },
      { urls: 'stun:stun3.l.google.com:19302' },
      { urls: 'stun:stun4.l.google.com:19302' }
    ]
  }

  getRTCPeerConnectionConfig() {
    return {
      iceServers: this.iceServers,
      iceTransportPolicy: 'all',
      bundlePolicy: 'max-bundle',
      rtcpMuxPolicy: 'require'
    }
  }

  async getUserMedia(constraints = { audio: true, video: true }) {
    try {
      const stream = await navigator.mediaDevices.getUserMedia(constraints)
      this.localStream.value = stream
      return stream
    } catch (error) {
      console.error('getUserMedia error:', error)
      throw error
    }
  }

  async getDisplayMedia(constraints = { video: true, audio: true }) {
    try {
      const stream = await navigator.mediaDevices.getDisplayMedia(constraints)
      return stream
    } catch (error) {
      console.error('getDisplayMedia error:', error)
      throw error
    }
  }

  async createPeer(peerId, isInitiator = false) {
    const existingPeer = this.peers.value.get(peerId)
    if (existingPeer) {
      return existingPeer
    }

    const peer = new RTCPeerConnection(this.getRTCPeerConnectionConfig())
    
    peer.onicecandidate = (event) => {
      if (event.candidate) {
        this.signalingCallback({
          type: 'ice_candidate',
          target_user_id: peerId,
          candidate: event.candidate
        })
      }
    }

    peer.oniceconnectionstatechange = () => {
      console.log(`ICE connection state for ${peerId}:`, peer.iceConnectionState)
      
      if (peer.iceConnectionState === 'failed') {
        peer.restartIce()
      }
    }

    peer.onconnectionstatechange = () => {
      console.log(`Connection state for ${peerId}:`, peer.connectionState)
    }

    peer.ontrack = (event) => {
      const [remoteStream] = event.streams
      this.remoteStreams.value.set(peerId, remoteStream)
    }

    this.peers.value.set(peerId, peer)
    return peer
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

  async handleOffer(peerId, offer) {
    let peer = this.peers.value.get(peerId)
    if (!peer) {
      peer = await this.createPeer(peerId, false)
    }

    try {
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
    const peer = this.peers.value.get(peerId)
    if (!peer) {
      console.warn(`Peer ${peerId} not found for answer`)
      return
    }

    try {
      await peer.setRemoteDescription(new RTCSessionDescription(answer))
    } catch (error) {
      console.error('handleAnswer error:', error)
      throw error
    }
  }

  async handleIceCandidate(peerId, candidate) {
    const peer = this.peers.value.get(peerId)
    if (!peer) {
      console.warn(`Peer ${peerId} not found for ICE candidate`)
      return
    }

    try {
      if (candidate) {
        await peer.addIceCandidate(new RTCIceCandidate(candidate))
      }
    } catch (error) {
      console.error('handleIceCandidate error:', error)
    }
  }

  addTracksToPeer(peer, stream, streamType = 'camera') {
    if (!peer || !stream) return

    stream.getTracks().forEach(track => {
      const sender = peer.getSenders().find(s => 
        s.track && s.track.kind === track.kind && 
        (streamType === 'screen' ? !s.track.label.includes('screen') : s.track.label.includes('screen'))
      )
      
      if (!sender) {
        peer.addTrack(track, stream)
      }
    })
  }

  removeTracksFromPeer(peer, stream) {
    if (!peer || !stream) return

    const senders = peer.getSenders()
    stream.getTracks().forEach(track => {
      const sender = senders.find(s => s.track === track)
      if (sender) {
        peer.removeTrack(sender)
      }
    })
  }

  closePeer(peerId) {
    const peer = this.peers.value.get(peerId)
    if (peer) {
      peer.close()
      this.peers.value.delete(peerId)
    }
    this.remoteStreams.value.delete(peerId)
  }

  closeAllPeers() {
    this.peers.value.forEach((peer, peerId) => {
      peer.close()
    })
    this.peers.value.clear()
    this.remoteStreams.value.clear()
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

  stopStream(stream) {
    if (!stream) return
    stream.getTracks().forEach(track => {
      track.stop()
    })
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
    const peer = this.peers.value.get(peerId)
    if (!peer) return null
    return peer.getStats()
  }

  async getAllPeersStats() {
    const stats = {}
    for (const [peerId, peer] of this.peers.value) {
      try {
        stats[peerId] = await peer.getStats()
      } catch (error) {
        console.error(`Failed to get stats for peer ${peerId}:`, error)
      }
    }
    return stats
  }
}

export default WebRTCService
