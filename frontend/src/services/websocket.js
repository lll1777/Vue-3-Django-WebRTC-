import ReconnectingWebSocket from 'reconnecting-websocket'

export class WebSocketService {
  constructor(url) {
    this.url = url
    this.ws = null
    this.eventHandlers = new Map()
    this.isConnected = false
  }

  async connect() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}${this.url}`
    
    this.ws = new ReconnectingWebSocket(wsUrl, [], {
      maxReconnectionDelay: 10000,
      minReconnectionDelay: 1000,
      reconnectionDelayGrowFactor: 1.3,
      connectionTimeout: 4000,
      maxRetries: 10,
      debug: false
    })

    this.ws.onopen = () => {
      this.isConnected = true
      this.emit('connected')
    }

    this.ws.onclose = () => {
      this.isConnected = false
      this.emit('disconnected')
    }

    this.ws.onerror = (error) => {
      this.emit('error', error)
    }

    this.ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data.type) {
          this.emit(data.type, data)
        }
      } catch (error) {
        console.error('WebSocket message parse error:', error)
      }
    }

    return new Promise((resolve, reject) => {
      const onConnect = () => {
        this.off('connected', onConnect)
        resolve()
      }
      const onError = (error) => {
        this.off('error', onError)
        reject(error)
      }
      
      this.on('connected', onConnect)
      this.on('error', onError)
    })
  }

  disconnect() {
    if (this.ws) {
      this.ws.close()
      this.ws = null
    }
    this.isConnected = false
  }

  send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
    } else {
      console.warn('WebSocket is not connected. Message not sent:', data)
    }
  }

  on(event, handler) {
    if (!this.eventHandlers.has(event)) {
      this.eventHandlers.set(event, [])
    }
    this.eventHandlers.get(event).push(handler)
  }

  off(event, handler) {
    const handlers = this.eventHandlers.get(event)
    if (handlers) {
      const index = handlers.indexOf(handler)
      if (index > -1) {
        handlers.splice(index, 1)
      }
    }
  }

  emit(event, data) {
    const handlers = this.eventHandlers.get(event)
    if (handlers) {
      handlers.forEach(handler => {
        try {
          handler(data)
        } catch (error) {
          console.error(`WebSocket event handler error for ${event}:`, error)
        }
      })
    }
  }
}

export default WebSocketService
