import { ref, reactive, computed, watch } from 'vue'

const DB_NAME = 'WhiteboardDB'
const DB_VERSION = 2
const STORE_NAMES = {
  operations: 'operations',
  checkpoints: 'checkpoints',
  syncState: 'syncState'
}

export class IndexedDBStore {
  constructor(roomId) {
    this.roomId = roomId
    this.db = null
    this.isReady = false
    this.initPromise = null
  }

  async init() {
    if (this.initPromise) {
      return this.initPromise
    }

    this.initPromise = new Promise((resolve, reject) => {
      const request = indexedDB.open(`${DB_NAME}_${this.roomId}`, DB_VERSION)

      request.onerror = () => {
        console.error('IndexedDB open error:', request.error)
        this.isReady = false
        reject(request.error)
      }

      request.onsuccess = () => {
        this.db = request.result
        this.isReady = true
        console.log(`IndexedDB initialized for room ${this.roomId}`)
        resolve(this.db)
      }

      request.onupgradeneeded = (event) => {
        const db = event.target.result

        if (!db.objectStoreNames.contains(STORE_NAMES.operations)) {
          const opStore = db.createObjectStore(STORE_NAMES.operations, { 
            keyPath: 'operation_id' 
          })
          opStore.createIndex('by_lamport', 'version.lamport_timestamp', { unique: false })
          opStore.createIndex('by_sequence', 'version.sequence', { unique: false })
          opStore.createIndex('by_status', 'status', { unique: false })
          opStore.createIndex('by_created', 'createdAt', { unique: false })
        }

        if (!db.objectStoreNames.contains(STORE_NAMES.checkpoints)) {
          db.createObjectStore(STORE_NAMES.checkpoints, { 
            keyPath: 'checkpointId' 
          })
        }

        if (!db.objectStoreNames.contains(STORE_NAMES.syncState)) {
          db.createObjectStore(STORE_NAMES.syncState, { 
            keyPath: 'key' 
          })
        }
      }
    })

    return this.initPromise
  }

  async saveOperation(operation) {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.operations], 'readwrite')
      const store = transaction.objectStore(STORE_NAMES.operations)
      
      const record = {
        ...operation,
        createdAt: operation.createdAt || Date.now(),
        updatedAt: Date.now()
      }

      const request = store.put(record)

      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }

  async saveOperations(operations) {
    if (!this.isReady) {
      await this.init()
    }

    const results = []
    for (const op of operations) {
      try {
        const result = await this.saveOperation(op)
        results.push(result)
      } catch (e) {
        console.error('Failed to save operation:', e)
      }
    }
    return results
  }

  async getOperation(operationId) {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.operations], 'readonly')
      const store = transaction.objectStore(STORE_NAMES.operations)
      const request = store.get(operationId)

      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }

  async getOperationsByStatus(status) {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.operations], 'readonly')
      const store = transaction.objectStore(STORE_NAMES.operations)
      const index = store.index('by_status')
      const request = index.getAll(status)

      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }

  async getPendingOperations() {
    return this.getOperationsByStatus('pending')
  }

  async getFailedOperations() {
    return this.getOperationsByStatus('failed')
  }

  async getOperationsSince(minLamport) {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.operations], 'readonly')
      const store = transaction.objectStore(STORE_NAMES.operations)
      const index = store.index('by_lamport')
      
      const range = IDBKeyRange.lowerBound(minLamport, true)
      const request = index.getAll(range)

      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }

  async getAllOperations() {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.operations], 'readonly')
      const store = transaction.objectStore(STORE_NAMES.operations)
      const request = store.getAll()

      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }

  async updateOperationStatus(operationId, status, error = null) {
    const op = await this.getOperation(operationId)
    if (op) {
      op.status = status
      op.updatedAt = Date.now()
      if (error) {
        op.lastError = error
      }
      return this.saveOperation(op)
    }
    return null
  }

  async deleteOperation(operationId) {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.operations], 'readwrite')
      const store = transaction.objectStore(STORE_NAMES.operations)
      const request = store.delete(operationId)

      request.onsuccess = () => resolve()
      request.onerror = () => reject(request.error)
    })
  }

  async saveSyncState(syncState) {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.syncState], 'readwrite')
      const store = transaction.objectStore(STORE_NAMES.syncState)
      
      const record = {
        key: 'current',
        ...syncState,
        updatedAt: Date.now()
      }

      const request = store.put(record)

      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }

  async getSyncState() {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.syncState], 'readonly')
      const store = transaction.objectStore(STORE_NAMES.syncState)
      const request = store.get('current')

      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }

  async saveCheckpoint(checkpoint) {
    if (!this.isReady) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      const transaction = this.db.transaction([STORE_NAMES.checkpoints], 'readwrite')
      const store = transaction.objectStore(STORE_NAMES.checkpoints)
      
      const record = {
        ...checkpoint,
        checkpointId: `cp_${Date.now()}`,
        createdAt: Date.now()
      }

      const request = store.put(record)

      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  }

  async clearAll() {
    if (!this.isReady) {
      await this.init()
    }

    const stores = Object.values(STORE_NAMES)
    
    for (const storeName of stores) {
      await new Promise((resolve, reject) => {
        const transaction = this.db.transaction([storeName], 'readwrite')
        const store = transaction.objectStore(storeName)
        const request = store.clear()
        
        request.onsuccess = () => resolve()
        request.onerror = () => reject(request.error)
      })
    }

    console.log(`Cleared all data for room ${this.roomId}`)
  }

  close() {
    if (this.db) {
      this.db.close()
      this.db = null
      this.isReady = false
    }
  }
}


export class WhiteboardOperationManager {
  constructor(roomId, userId, options = {}) {
    this.roomId = roomId
    this.userId = userId
    
    this.options = {
      maxPendingOperations: 500,
      maxRetries: 10,
      initialRetryDelay: 1000,
      maxRetryDelay: 30000,
      syncOnConnect: true,
      ...options
    }
    
    this.store = new IndexedDBStore(roomId)
    
    this.localClock = reactive({
      sequence: 0,
      lamport: 0
    })
    
    this.userClocks = reactive({})
    
    this.pendingOperations = reactive(new Map())
    this.sentOperations = reactive(new Map())
    this.confirmedOperations = reactive(new Set())
    this.failedOperations = reactive([])
    
    this.operationIdCounter = 0
    
    this.retryTimer = null
    this.isConnected = false
    this.isSyncing = false
    
    this.eventCallbacks = {
      operation: [],
      sync: [],
      error: [],
      status: []
    }
    
    this.syncState = reactive({
      isSynced: false,
      lastSyncAt: null,
      operationCount: 0,
      maxLamport: 0
    })
  }

  async init() {
    await this.store.init()
    
    const savedState = await this.store.getSyncState()
    if (savedState) {
      if (savedState.localClock) {
        this.localClock.sequence = savedState.localClock.sequence || 0
        this.localClock.lamport = savedState.localClock.lamport || 0
      }
      if (savedState.userClocks) {
        Object.assign(this.userClocks, savedState.userClocks)
      }
      console.log('Loaded saved sync state:', savedState)
    }
    
    const pending = await this.store.getPendingOperations()
    const failed = await this.store.getFailedOperations()
    
    pending.forEach(op => {
      this.pendingOperations.set(op.operation_id, op)
    })
    
    failed.forEach(op => {
      this.failedOperations.push(op)
    })
    
    console.log(`Initialized operation manager: ${pending.length} pending, ${failed.length} failed`)
    
    return this
  }

  generateOperationId() {
    this.operationIdCounter++
    return `wb_${this.userId}_${Date.now()}_${this.operationIdCounter}`
  }

  tickClock(remoteLamport = null) {
    if (remoteLamport !== null) {
      this.localClock.lamport = Math.max(this.localClock.lamport, remoteLamport)
    }
    this.localClock.sequence++
    this.localClock.lamport++
    
    return {
      sequence: this.localClock.sequence,
      lamport: this.localClock.lamport
    }
  }

  getVersion() {
    return {
      user_id: this.userId,
      sequence: this.localClock.sequence,
      lamport_timestamp: this.localClock.lamport
    }
  }

  createOperation(action, payload, parentId = null) {
    const operationId = this.generateOperationId()
    const clock = this.tickClock()
    
    const operation = {
      operation_id: operationId,
      room_id: this.roomId,
      user_id: this.userId,
      action,
      payload: {
        ...payload,
        page: payload.page || 1
      },
      version: {
        user_id: this.userId,
        sequence: clock.sequence,
        lamport_timestamp: clock.lamport
      },
      parent_id: parentId,
      status: 'pending',
      createdAt: Date.now(),
      retries: 0
    }
    
    return operation
  }

  async submitOperation(action, payload, parentId = null) {
    const operation = this.createOperation(action, payload, parentId)
    
    this.pendingOperations.set(operation.operation_id, operation)
    
    await this.store.saveOperation(operation)
    
    this.emit('operation', { type: 'created', operation })
    
    if (this.isConnected) {
      await this.sendOperation(operation)
    }
    
    return operation
  }

  async sendOperation(operation) {
    if (!this.isConnected) {
      console.log('Not connected, operation queued:', operation.operation_id)
      return false
    }
    
    const ws = window.classroomWs
    if (!ws || !ws.isConnected) {
      console.log('WebSocket not available')
      return false
    }
    
    try {
      const message = {
        type: 'whiteboard_action',
        operation_id: operation.operation_id,
        action: operation.action,
        payload: operation.payload,
        sequence: operation.version.sequence,
        version: operation.version,
        parent_id: operation.parent_id
      }
      
      ws.send(message)
      
      operation.status = 'sent'
      operation.sentAt = Date.now()
      
      this.pendingOperations.delete(operation.operation_id)
      this.sentOperations.set(operation.operation_id, operation)
      
      await this.store.updateOperationStatus(operation.operation_id, 'sent')
      
      console.log('Sent operation:', operation.operation_id)
      this.emit('operation', { type: 'sent', operation })
      
      return true
    } catch (e) {
      console.error('Failed to send operation:', e)
      await this.markAsFailed(operation.operation_id, e.message)
      return false
    }
  }

  async handleAck(ackData) {
    const { operation_id: opId, version, status } = ackData
    
    const op = this.sentOperations.get(opId)
    if (!op) {
      console.log('Received ack for unknown operation:', opId)
      return
    }
    
    this.sentOperations.delete(opId)
    this.confirmedOperations.add(opId)
    
    op.status = 'confirmed'
    op.confirmedAt = Date.now()
    
    if (version) {
      if (version.lamport_timestamp > this.localClock.lamport) {
        this.localClock.lamport = version.lamport_timestamp
      }
      
      const userClock = this.userClocks[op.user_id] || { sequence: 0, lamport: 0 }
      userClock.sequence = Math.max(userClock.sequence, version.sequence)
      userClock.lamport = Math.max(userClock.lamport, version.lamport_timestamp)
      this.userClocks[op.user_id] = userClock
    }
    
    await this.store.updateOperationStatus(opId, 'confirmed')
    
    console.log('Operation confirmed:', opId)
    this.emit('operation', { type: 'confirmed', operation: op })
    
    await this.saveCurrentState()
  }

  async handleRemoteOperation(remoteOp) {
    const { operation_id: opId, version, user_id: remoteUserId } = remoteOp
    
    if (this.confirmedOperations.has(opId)) {
      console.log('Ignoring duplicate remote operation:', opId)
      return null
    }
    
    if (version) {
      this.tickClock(version.lamport_timestamp)
      
      const userClock = this.userClocks[remoteUserId] || { sequence: 0, lamport: 0 }
      userClock.sequence = Math.max(userClock.sequence, version.sequence)
      userClock.lamport = Math.max(userClock.lamport, version.lamport_timestamp)
      this.userClocks[remoteUserId] = userClock
    }
    
    const localOp = {
      ...remoteOp,
      status: 'received',
      receivedAt: Date.now(),
      isRemote: true
    }
    
    this.confirmedOperations.add(opId)
    
    await this.store.saveOperation(localOp)
    
    console.log('Received remote operation:', opId)
    this.emit('operation', { type: 'received', operation: localOp })
    
    await this.saveCurrentState()
    
    return localOp
  }

  async markAsFailed(operationId, error) {
    let op = this.pendingOperations.get(operationId)
    if (!op) {
      op = this.sentOperations.get(operationId)
    }
    
    if (!op) {
      console.warn('Operation not found for failure:', operationId)
      return
    }
    
    this.pendingOperations.delete(operationId)
    this.sentOperations.delete(operationId)
    
    op.status = 'failed'
    op.lastError = error
    op.lastErrorAt = Date.now()
    op.retries = (op.retries || 0) + 1
    
    if (op.retries < this.options.maxRetries) {
      this.failedOperations.push(op)
      await this.store.updateOperationStatus(operationId, 'failed', error)
      this.emit('operation', { type: 'failed', operation: op, error })
    } else {
      console.warn(`Max retries reached for operation ${operationId}, abandoning`)
      await this.store.updateOperationStatus(operationId, 'abandoned', error)
      this.emit('operation', { type: 'abandoned', operation: op, error })
    }
  }

  async retryFailedOperations() {
    if (!this.isConnected || this.failedOperations.length === 0) {
      return 0
    }
    
    const toRetry = this.failedOperations.filter(
      op => op.retries < this.options.maxRetries
    )
    
    const retryCount = toRetry.length
    
    this.failedOperations = this.failedOperations.filter(
      op => op.retries >= this.options.maxRetries
    )
    
    for (const op of toRetry) {
      op.retries++
      this.pendingOperations.set(op.operation_id, op)
      await this.store.updateOperationStatus(op.operation_id, 'pending')
      
      setTimeout(() => {
        this.sendOperation(op)
      }, this.calculateDelay(op.retries))
    }
    
    console.log(`Retrying ${retryCount} failed operations`)
    
    return retryCount
  }

  calculateDelay(retryCount) {
    const delay = this.options.initialRetryDelay * Math.pow(2, retryCount - 1)
    return Math.min(delay, this.options.maxRetryDelay)
  }

  async requestSync() {
    if (!this.isConnected) {
      console.log('Not connected, cannot sync')
      return
    }
    
    const ws = window.classroomWs
    if (!ws || !ws.isConnected) {
      return
    }
    
    this.isSyncing = true
    this.emit('sync', { type: 'start' })
    
    const request = {
      type: 'whiteboard_sync_request',
      client_state: {
        max_lamport: this.localClock.lamport,
        user_sequences: this.userClocks,
        last_sync_at: this.syncState.lastSyncAt
      },
      known_operations: Array.from(this.confirmedOperations).slice(-100)
    }
    
    console.log('Requesting sync with state:', request.client_state)
    
    ws.send(request)
  }

  async handleSyncResponse(response) {
    const { sync_state: syncState, operations, is_full_sync } = response
    
    console.log(`Sync response: ${operations?.length || 0} operations, full_sync: ${is_full_sync}`)
    
    if (operations && operations.length > 0) {
      const sortedOps = operations.sort((a, b) => {
        const aLamp = a.version?.lamport_timestamp || 0
        const bLamp = b.version?.lamport_timestamp || 0
        return aLamp - bLamp
      })
      
      for (const op of sortedOps) {
        if (!this.confirmedOperations.has(op.operation_id)) {
          await this.handleRemoteOperation(op)
          
          this.emit('sync', { type: 'operation', operation: op })
        }
      }
    }
    
    if (syncState) {
      if (syncState.max_lamport > this.localClock.lamport) {
        this.localClock.lamport = syncState.max_lamport
      }
      
      if (syncState.user_clocks) {
        Object.entries(syncState.user_clocks).forEach(([userId, clock]) => {
          const existing = this.userClocks[userId] || { sequence: 0, lamport: 0 }
          this.userClocks[userId] = {
            sequence: Math.max(existing.sequence, clock.sequence),
            lamport: Math.max(existing.lamport, clock.lamport)
          }
        })
      }
    }
    
    this.syncState.isSynced = true
    this.syncState.lastSyncAt = Date.now()
    this.syncState.operationCount = this.confirmedOperations.size
    this.syncState.maxLamport = this.localClock.lamport
    
    this.isSyncing = false
    
    await this.saveCurrentState()
    
    this.emit('sync', { 
      type: 'complete', 
      operationCount: operations?.length || 0,
      isFullSync: is_full_sync
    })
    
    console.log('Sync complete, state:', this.syncState)
  }

  async sendPendingOperations() {
    const pendingIds = Array.from(this.pendingOperations.keys())
    
    for (const opId of pendingIds) {
      const op = this.pendingOperations.get(opId)
      if (op) {
        await this.sendOperation(op)
      }
    }
    
    await this.retryFailedOperations()
  }

  async saveCurrentState() {
    const state = {
      localClock: { ...this.localClock },
      userClocks: { ...this.userClocks },
      syncState: { ...this.syncState }
    }
    
    await this.store.saveSyncState(state)
  }

  onConnected() {
    console.log('Operation manager connected')
    this.isConnected = true
    this.emit('status', { type: 'connected' })
    
    if (this.options.syncOnConnect) {
      setTimeout(() => this.requestSync(), 500)
    }
    
    setTimeout(() => this.sendPendingOperations(), 1000)
    
    this.startRetryTimer()
  }

  onDisconnected() {
    console.log('Operation manager disconnected')
    this.isConnected = false
    this.stopRetryTimer()
    this.emit('status', { type: 'disconnected' })
  }

  startRetryTimer() {
    this.stopRetryTimer()
    this.retryTimer = setInterval(() => {
      if (this.isConnected && this.failedOperations.length > 0) {
        this.retryFailedOperations()
      }
    }, 5000)
  }

  stopRetryTimer() {
    if (this.retryTimer) {
      clearInterval(this.retryTimer)
      this.retryTimer = null
    }
  }

  on(event, callback) {
    if (this.eventCallbacks[event]) {
      this.eventCallbacks[event].push(callback)
    }
  }

  off(event, callback) {
    if (this.eventCallbacks[event]) {
      const index = this.eventCallbacks[event].indexOf(callback)
      if (index > -1) {
        this.eventCallbacks[event].splice(index, 1)
      }
    }
  }

  emit(event, data) {
    if (this.eventCallbacks[event]) {
      this.eventCallbacks[event].forEach(cb => {
        try {
          cb(data)
        } catch (e) {
          console.error(`Event callback error for ${event}:`, e)
        }
      })
    }
  }

  getStats() {
    return {
      localClock: { ...this.localClock },
      userClocks: { ...this.userClocks },
      pendingCount: this.pendingOperations.size,
      sentCount: this.sentOperations.size,
      confirmedCount: this.confirmedOperations.size,
      failedCount: this.failedOperations.length,
      syncState: { ...this.syncState },
      isConnected: this.isConnected,
      isSyncing: this.isSyncing
    }
  }

  async clearAll() {
    this.localClock.sequence = 0
    this.localClock.lamport = 0
    this.userClocks = {}
    this.pendingOperations.clear()
    this.sentOperations.clear()
    this.confirmedOperations.clear()
    this.failedOperations = []
    
    await this.store.clearAll()
    
    console.log('Cleared all operation data')
  }

  async destroy() {
    this.stopRetryTimer()
    await this.saveCurrentState()
    this.store.close()
    
    this.eventCallbacks = {
      operation: [],
      sync: [],
      error: [],
      status: []
    }
    
    console.log('Operation manager destroyed')
  }
}


export class WhiteboardSynchronizer {
  constructor(roomId, userId) {
    this.roomId = roomId
    this.userId = userId
    this.opManager = new WhiteboardOperationManager(roomId, userId)
    
    this.isInitialized = false
    this.applyOperationCallback = null
  }

  async init() {
    if (this.isInitialized) {
      return
    }
    
    await this.opManager.init()
    
    this.opManager.on('operation', this.handleOperationEvent.bind(this))
    this.opManager.on('sync', this.handleSyncEvent.bind(this))
    
    this.isInitialized = true
    console.log('Whiteboard synchronizer initialized')
  }

  handleOperationEvent(event) {
    const { type, operation } = event
    
    switch (type) {
      case 'created':
        console.log('Operation created:', operation.operation_id)
        break
      case 'sent':
        console.log('Operation sent:', operation.operation_id)
        break
      case 'confirmed':
        console.log('Operation confirmed:', operation.operation_id)
        break
      case 'received':
        console.log('Operation received from remote:', operation.operation_id)
        if (this.applyOperationCallback) {
          this.applyOperationCallback(operation)
        }
        break
      case 'failed':
        console.log('Operation failed:', operation.operation_id, event.error)
        break
      case 'abandoned':
        console.warn('Operation abandoned:', operation.operation_id)
        break
    }
  }

  handleSyncEvent(event) {
    const { type, operation } = event
    
    switch (type) {
      case 'start':
        console.log('Starting sync...')
        break
      case 'operation':
        console.log('Sync operation:', operation.operation_id)
        if (this.applyOperationCallback) {
          this.applyOperationCallback(operation)
        }
        break
      case 'complete':
        console.log('Sync complete,', event.operationCount, 'operations applied')
        break
    }
  }

  setApplyOperationCallback(callback) {
    this.applyOperationCallback = callback
  }

  async submitDrawAction(payload) {
    return this.opManager.submitOperation('draw', payload)
  }

  async submitClearAction(page = 1) {
    return this.opManager.submitOperation('clear', { page })
  }

  async submitLockAction(locked) {
    return this.opManager.submitOperation('lock', { locked })
  }

  async submitBackgroundAction(color, page = 1) {
    return this.opManager.submitOperation('background', { color, page })
  }

  handleWebSocketMessage(message) {
    const { type } = message
    
    switch (type) {
      case 'whiteboard_action':
        this.opManager.handleRemoteOperation(message)
        break
      case 'whiteboard_ack':
        this.opManager.handleAck(message)
        break
      case 'whiteboard_sync_response':
        this.opManager.handleSyncResponse(message)
        break
      case 'whiteboard_sync_required':
        console.log('Server requested sync')
        this.opManager.requestSync()
        break
    }
  }

  onConnected() {
    this.opManager.onConnected()
  }

  onDisconnected() {
    this.opManager.onDisconnected()
  }

  getStats() {
    return this.opManager.getStats()
  }

  async destroy() {
    await this.opManager.destroy()
  }
}

export default WhiteboardOperationManager
