import ReconnectingWebSocket from 'reconnecting-websocket'

export class WebSocketService {
  constructor(url) {
    this.url = url
    this.ws = null
    this.eventHandlers = new Map()
    this.isConnected = false
    this.isInitialized = false
    
    this.heartbeatInterval = 30000
    this.heartbeatTimeout = 60000
    this.lastHeartbeat = Date.now()
    this.heartbeatTimer = null
    
    this.messageQueue = []
    this.maxQueueSize = 1000
    this.isReconnecting = false
    this.reconnectAttempts = 0
    this.maxReconnectAttempts = 10
    
    this.sequenceCache = new Map()
    this.operationIds = new Set()
    this.maxCachedIds = 10000
    
    this.onReconnected = null
  }

  async connect() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${window.location.host}${this.url}`
    
    if (this.ws) {
      this.cleanup()
    }
    
    this.ws = new ReconnectingWebSocket(wsUrl, [], {
      maxReconnectionDelay: 10000,
      minReconnectionDelay: 1000,
      reconnectionDelayGrowFactor: 1.3,
      connectionTimeout: 10000,
      maxRetries: Infinity,
      debug: false
    })

    this.ws.onopen = () => {
      this.isConnected = true
      this.lastHeartbeat = Date.now()
      this.isReconnecting = false
      this.reconnectAttempts = 0
      
      this.startHeartbeat()
      
      this.processMessageQueue()
      
      this.emit('connected')
    }

    this.ws.onclose = (event) => {
      console.log('WebSocket closed:', event.code, event.reason)
      this.isConnected = false
      this.stopHeartbeat()
      
      if (event.code === 1000 || event.code === 1001) {
        this.emit('disconnected')
      } else {
        this.isReconnecting = true
        this.reconnectAttempts++
        this.emit('reconnecting', { attempts: this.reconnectAttempts })
      }
    }

    this.ws.onerror = (error) => {
      console.error('WebSocket error:', error)
      this.emit('error', error)
    }

    this.ws.onmessage = (event) => {
      this.lastHeartbeat = Date.now()
      
      try {
        const data = JSON.parse(event.data)
        if (data.type) {
          if (data.type === 'heartbeat') {
            this.handleHeartbeat(data)
          } else if (data.type === 'heartbeat_ack') {
          } else {
            this.emit(data.type, data)
          }
        }
      } catch (error) {
        console.error('WebSocket message parse error:', error)
      }
    }

    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        this.off('connected', onConnect)
        this.off('error', onError)
        reject(new Error('WebSocket connection timeout'))
      }, 15000)
      
      const onConnect = () => {
        clearTimeout(timeout)
        this.off('connected', onConnect)
        this.off('error', onError)
        resolve()
      }
      
      const onError = (error) => {
        clearTimeout(timeout)
        this.off('connected', onConnect)
        this.off('error', onError)
        reject(error)
      }
      
      this.on('connected', onConnect)
      this.on('error', onError)
    })
  }

  startHeartbeat() {
    this.stopHeartbeat()
    
    this.heartbeatTimer = setInterval(() => {
      if (this.isConnected) {
        const now = Date.now()
        if (now - this.lastHeartbeat > this.heartbeatTimeout) {
          console.warn('Heartbeat timeout, closing connection')
          this.ws?.close(4000, 'Heartbeat timeout')
        } else {
          this.send({ type: 'heartbeat' })
        }
      }
    }, this.heartbeatInterval)
  }

  stopHeartbeat() {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer)
      this.heartbeatTimer = null
    }
  }

  handleHeartbeat(data) {
    this.lastHeartbeat = Date.now()
  }

  send(data) {
    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data))
      return true
    } else {
      console.warn('WebSocket is not connected. Queueing message:', data?.type)
      this.queueMessage(data)
      return false
    }
  }

  queueMessage(data) {
    if (this.messageQueue.length >= this.maxQueueSize) {
      const removed = this.messageQueue.shift()
      console.warn('Message queue full, removing oldest message:', removed?.type)
    }
    this.messageQueue.push({
      data,
      timestamp: Date.now()
    })
  }

  processMessageQueue() {
    if (!this.isConnected || this.messageQueue.length === 0) {
      return
    }
    
    console.log(`Processing ${this.messageQueue.length} queued messages`)
    
    while (this.messageQueue.length > 0) {
      const item = this.messageQueue.shift()
      if (item && item.data) {
        const age = Date.now() - item.timestamp
        if (age < 300000) {
          this.send(item.data)
        } else {
          console.warn('Message too old, discarding:', item.data?.type)
        }
      }
    }
  }

  queueWhiteboardAction(action, payload, operationId) {
    if (this.operationIds.has(operationId)) {
      console.warn('Duplicate operation, skipping:', operationId)
      return false
    }
    
    if (this.operationIds.size >= this.maxCachedIds) {
      const arr = Array.from(this.operationIds)
      this.operationIds = new Set(arr.slice(-this.maxCachedIds / 2))
    }
    
    this.operationIds.add(operationId)
    return true
  }

  isOperationSent(operationId) {
    return this.operationIds.has(operationId)
  }

  disconnect() {
    console.log('Disconnecting WebSocket...')
    this.isConnected = false
    this.isReconnecting = false
    
    if (this.ws) {
      this.ws.close(1000, 'User initiated disconnect')
      this.ws = null
    }
    
    this.cleanup()
    
    this.emit('disconnected')
  }

  cleanup() {
    this.stopHeartbeat()
    this.messageQueue = []
    this.sequenceCache.clear()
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

export class WeakNetworkManager {
  constructor() {
    this.pendingOperations = new Map()
    this.sentOperations = new Map()
    this.failedOperations = []
    this.maxPendingSize = 500
    this.retryInterval = 5000
    this.retryTimer = null
    this.maxRetries = 10
  }

  addPending(operationId, operation, sequence) {
    if (this.pendingOperations.size >= this.maxPendingSize) {
      const sortedKeys = Array.from(this.pendingOperations.keys())
        .sort((a, b) => {
          const aOp = this.pendingOperations.get(a)
          const bOp = this.pendingOperations.get(b)
          return aOp.timestamp - bOp.timestamp
        })
      
      const removeCount = Math.floor(this.maxPendingSize * 0.1)
      for (let i = 0; i < removeCount; i++) {
        this.pendingOperations.delete(sortedKeys[i])
      }
    }
    
    this.pendingOperations.set(operationId, {
      operation,
      sequence,
      timestamp: Date.now(),
      retries: 0,
      status: 'pending'
    })
  }

  markAsSent(operationId) {
    if (this.pendingOperations.has(operationId)) {
      const op = this.pendingOperations.get(operationId)
      op.status = 'sent'
      op.sentAt = Date.now()
      this.sentOperations.set(operationId, op)
      this.pendingOperations.delete(operationId)
    }
  }

  markAsFailed(operationId, error) {
    if (this.pendingOperations.has(operationId)) {
      const op = this.pendingOperations.get(operationId)
      op.status = 'failed'
      op.error = error
      op.lastErrorAt = Date.now()
      this.failedOperations.push(op)
      this.pendingOperations.delete(operationId)
    }
  }

  markAsConfirmed(operationId) {
    this.sentOperations.delete(operationId)
  }

  getPendingOperations() {
    return Array.from(this.pendingOperations.values())
  }

  getFailedOperations() {
    return [...this.failedOperations]
  }

  retryFailed(sendCallback) {
    const retryOps = this.failedOperations.filter(op => op.retries < this.maxRetries)
    const abandonOps = this.failedOperations.filter(op => op.retries >= this.maxRetries)
    
    if (abandonOps.length > 0) {
      console.warn(`Abandoning ${abandonOps.length} operations after max retries`)
    }
    
    this.failedOperations = abandonOps
    
    for (const op of retryOps) {
      op.retries++
      op.status = 'retrying'
      this.pendingOperations.set(op.operation.operationId, op)
      sendCallback(op.operation)
    }
    
    return retryOps.length
  }

  startRetryLoop(sendCallback) {
    this.stopRetryLoop()
    
    this.retryTimer = setInterval(() => {
      if (this.failedOperations.length > 0) {
        this.retryFailed(sendCallback)
      }
    }, this.retryInterval)
  }

  stopRetryLoop() {
    if (this.retryTimer) {
      clearInterval(this.retryTimer)
      this.retryTimer = null
    }
  }

  getStats() {
    return {
      pending: this.pendingOperations.size,
      sent: this.sentOperations.size,
      failed: this.failedOperations.length
    }
  }

  clearAll() {
    this.pendingOperations.clear()
    this.sentOperations.clear()
    this.failedOperations = []
  }
}

export default WebSocketService
