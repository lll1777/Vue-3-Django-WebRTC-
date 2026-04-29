<template>
  <div class="whiteboard-container" :class="{ 'whiteboard-locked': isLocked, 'syncing': isSyncing }">
    <div class="whiteboard-toolbar">
      <div class="toolbar-group">
        <el-tooltip content="选择工具" placement="top">
          <el-button
            :type="currentTool === 'select' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('select')"
          >
            <el-icon><Pointer /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="铅笔" placement="top">
          <el-button
            :type="currentTool === 'pencil' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('pencil')"
          >
            <el-icon><Edit /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="直线" placement="top">
          <el-button
            :type="currentTool === 'line' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('line')"
          >
            <el-icon><Minus /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="矩形" placement="top">
          <el-button
            :type="currentTool === 'rectangle' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('rectangle')"
          >
            <el-icon><Crop /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="圆形" placement="top">
          <el-button
            :type="currentTool === 'circle' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('circle')"
          >
            <el-icon><CircleCheck /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="箭头" placement="top">
          <el-button
            :type="currentTool === 'arrow' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('arrow')"
          >
            <el-icon><Right /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="文本" placement="top">
          <el-button
            :type="currentTool === 'text' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('text')"
          >
            <el-icon><Document /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="荧光笔" placement="top">
          <el-button
            :type="currentTool === 'highlighter' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('highlighter')"
          >
            <el-icon><Sunny /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="橡皮擦" placement="top">
          <el-button
            :type="currentTool === 'eraser' ? 'primary' : 'default'"
            circle
            size="small"
            @click="selectTool('eraser')"
          >
            <el-icon><Delete /></el-icon>
          </el-button>
        </el-tooltip>
      </div>
      
      <el-divider direction="vertical" />
      
      <div class="toolbar-group">
        <el-tooltip content="颜色" placement="top">
          <el-color-picker
            v-model="currentColor"
            size="small"
            :predefine="predefineColors"
            @change="onColorChange"
          />
        </el-tooltip>
        
        <el-tooltip content="粗细" placement="top">
          <div class="stroke-width-control">
            <el-slider
              v-model="strokeWidth"
              :min="1"
              :max="50"
              :show-input="false"
              style="width: 100px"
            />
            <div class="stroke-preview" :style="{ width: strokeWidth + 'px', height: strokeWidth + 'px', backgroundColor: currentColor }"></div>
          </div>
        </el-tooltip>
        
        <el-tooltip content="透明度" placement="top">
          <el-slider
            v-model="opacity"
            :min="10"
            :max="100"
            :show-input="false"
            style="width: 80px"
          />
        </el-tooltip>
      </div>
      
      <el-divider direction="vertical" />
      
      <div class="toolbar-group">
        <el-tooltip content="撤销" placement="top">
          <el-button
            circle
            size="small"
            :disabled="historyIndex <= 0"
            @click="undo"
          >
            <el-icon><Back /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="重做" placement="top">
          <el-button
            circle
            size="small"
            :disabled="historyIndex >= history.length - 1"
            @click="redo"
          >
            <el-icon><Right /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="清空画布" placement="top">
          <el-button
            circle
            size="small"
            type="danger"
            @click="clearCanvas"
          >
            <el-icon><Trash /></el-icon>
          </el-button>
        </el-tooltip>
      </div>
      
      <el-divider direction="vertical" />
      
      <div class="toolbar-group">
        <el-tooltip content="上一页" placement="top">
          <el-button
            circle
            size="small"
            :disabled="currentPage <= 1"
            @click="prevPage"
          >
            <el-icon><ArrowLeft /></el-icon>
          </el-button>
        </el-tooltip>
        
        <span class="page-indicator">{{ currentPage }} / {{ totalPages }}</span>
        
        <el-tooltip content="下一页" placement="top">
          <el-button
            circle
            size="small"
            :disabled="currentPage >= totalPages"
            @click="nextPage"
          >
            <el-icon><ArrowRight /></el-icon>
          </el-button>
        </el-tooltip>
        
        <el-tooltip content="新建页面" placement="top">
          <el-button
            circle
            size="small"
            type="success"
            @click="addPage"
          >
            <el-icon><Plus /></el-icon>
          </el-button>
        </el-tooltip>
      </div>
      
      <el-divider direction="vertical" />
      
      <div class="toolbar-group">
        <el-tooltip content="背景颜色" placement="top">
          <el-color-picker
            v-model="bgColor"
            size="small"
            @change="onBgColorChange"
          />
        </el-tooltip>
        
        <el-tooltip content="插入图片" placement="top">
          <el-button
            circle
            size="small"
            @click="triggerImageUpload"
          >
            <el-icon><Picture /></el-icon>
          </el-button>
          <input
            ref="imageInputRef"
            type="file"
            accept="image/*"
            style="display: none"
            @change="handleImageUpload"
          />
        </el-tooltip>
        
        <el-tooltip :content="isLocked ? '解锁白板' : '锁定白板'" placement="top">
          <el-button
            :type="isLocked ? 'warning' : 'default'"
            circle
            size="small"
            @click="toggleLock"
          >
            <el-icon><component :is="isLocked ? 'Lock' : 'Unlock'" /></el-icon>
          </el-button>
        </el-tooltip>
      </div>
      
      <el-divider direction="vertical" />
      
      <div class="toolbar-group sync-status" v-if="pendingOperationsCount > 0">
        <el-icon class="sync-icon" :class="{ 'syncing': isSyncing }"><Loading /></el-icon>
        <span class="pending-count">{{ pendingOperationsCount }}</span>
      </div>
    </div>
    
    <div class="whiteboard-canvas-container" ref="canvasContainerRef">
      <canvas
        ref="canvasRef"
        class="whiteboard-canvas"
        @mousedown="onMouseDown"
        @mousemove="onMouseMove"
        @mouseup="onMouseUp"
        @mouseleave="onMouseUp"
        @wheel="onWheel"
      ></canvas>
      
      <div v-if="isLocked" class="locked-overlay">
        <el-icon class="locked-icon"><Lock /></el-icon>
        <p>白板已锁定</p>
      </div>
      
      <div v-if="isSyncing" class="sync-overlay">
        <el-icon class="sync-icon"><Loading /></el-icon>
        <p>正在同步白板数据...</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch, onBeforeUnmount } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Pointer, Edit, Minus, Crop, CircleCheck, Right,
  Document, Sunny, Delete, Back, Trash, ArrowLeft,
  ArrowRight, Plus, Picture, Lock, Unlock, Loading
} from '@element-plus/icons-vue'
import { useClassroomStore } from '@/stores/classroom'

const classroomStore = useClassroomStore()

const canvasRef = ref(null)
const canvasContainerRef = ref(null)
const imageInputRef = ref(null)

const ctx = ref(null)
const isDrawing = ref(false)
const currentTool = ref('pencil')
const currentColor = ref('#409eff')
const strokeWidth = ref(4)
const opacity = ref(100)
const bgColor = ref('#ffffff')

const isLocked = computed(() => classroomStore.whiteboardLocked)
const currentPage = ref(1)
const totalPages = ref(1)
)

const history = ref([])
const historyIndex = ref(-1)
const maxHistoryLength = ref(50)

const startPoint = ref({ x: 0, y: 0 })
const currentPath = ref([])

const isSyncing = ref(false)

const localSequence = ref(0)
const serverSequence = ref(0)
const pendingOperations = ref(new Map())
const sentOperations = ref(new Map())
const confirmedOperations = ref(new Set())
const failedOperations = ref([])

const operationIdCounter = ref(0)

const MAX_PENDING_SIZE = 500
const MAX_CACHE_SIZE = 10000
const RETRY_INTERVAL = 5000
const MAX_RETRIES = 10

const predefineColors = [
  '#ff4500',
  '#ff8c00',
  '#ffd700',
  '#90ee90',
  '#00ced1',
  '#1e90ff',
  '#c71585',
  '#409eff',
  '#67c23a',
  '#e6a23c',
  '#f56c6c',
  '#909399',
  '#000000',
  '#ffffff'
]

const pendingOperationsCount = computed(() => {
  return pendingOperations.value.size + failedOperations.value.length
})

const generateOperationId = () => {
  operationIdCounter.value++
  return `wb_${Date.now()}_${operationIdCounter.value}`
}

const getNextSequence = () => {
  localSequence.value++
  return localSequence.value
}

const selectTool = (tool) => {
  if (isLocked.value && tool !== 'select') {
    ElMessage.warning('白板已锁定，无法进行绘制')
    return
  }
  currentTool.value = tool
  updateCursor()
}

const updateCursor = () => {
  if (!canvasRef.value) return
  
  const cursorMap = {
    select: 'default',
    pencil: 'crosshair',
    line: 'crosshair',
    rectangle: 'crosshair',
    circle: 'crosshair',
    arrow: 'crosshair',
    text: 'text',
    highlighter: 'crosshair',
    eraser: 'crosshair'
  }
  
  canvasRef.value.style.cursor = cursorMap[currentTool.value] || 'default'
}

const getCanvasPoint = (e) => {
  const canvas = canvasRef.value
  if (!canvas) return { x: 0, y: 0 }
  
  const rect = canvas.getBoundingClientRect()
  return {
    x: e.clientX - rect.left,
    y: e.clientY - rect.top
  }
}

const onMouseDown = (e) => {
  if (isLocked.value && currentTool.value !== 'select') return
  
  isDrawing.value = true
  startPoint.value = getCanvasPoint(e)
  currentPath.value = [startPoint.value]
  
  if (currentTool.value === 'pencil' || currentTool.value === 'highlighter' || currentTool.value === 'eraser') {
    const context = ctx.value
    if (!context) return
    
    context.beginPath()
    context.moveTo(startPoint.value.x, startPoint.value.y)
  } else if (currentTool.value === 'text') {
    createTextInput(startPoint.value.x, startPoint.value.y)
  }
}

const onMouseMove = (e) => {
  if (!isDrawing.value) return
  
  const currentPoint = getCanvasPoint(e)
  currentPath.value.push(currentPoint)
  
  const context = ctx.value
  if (!context) return
  
  if (currentTool.value === 'pencil' || currentTool.value === 'highlighter') {
    context.lineTo(currentPoint.x, currentPoint.y)
    context.strokeStyle = currentColor.value
    context.lineWidth = strokeWidth.value
    context.lineCap = 'round'
    context.lineJoin = 'round'
    context.globalAlpha = opacity.value / 100
    
    if (currentTool.value === 'highlighter') {
      context.globalCompositeOperation = 'multiply'
    }
    
    context.stroke()
    context.globalCompositeOperation = 'source-over'
    context.globalAlpha = 1
    
  } else if (currentTool.value === 'eraser') {
    const eraserSize = strokeWidth.value * 2
    context.clearRect(
      currentPoint.x - eraserSize / 2,
      currentPoint.y - eraserSize / 2,
      eraserSize,
      eraserSize
    )
  }
}

const onMouseUp = (e) => {
  if (!isDrawing.value) return
  
  isDrawing.value = false
  
  const context = ctx.value
  const endPoint = getCanvasPoint(e)
  
  if (currentTool.value === 'line' || currentTool.value === 'arrow' || 
      currentTool.value === 'rectangle' || currentTool.value === 'circle') {
    
    context.beginPath()
    context.strokeStyle = currentColor.value
    context.lineWidth = strokeWidth.value
    context.lineCap = 'round'
    context.lineJoin = 'round'
    context.globalAlpha = opacity.value / 100
    
    if (currentTool.value === 'line') {
      context.moveTo(startPoint.value.x, startPoint.value.y)
      context.lineTo(endPoint.x, endPoint.y)
      
    } else if (currentTool.value === 'arrow') {
      drawArrow(startPoint.value.x, startPoint.value.y, endPoint.x, endPoint.y)
      
    } else if (currentTool.value === 'rectangle') {
      const width = endPoint.x - startPoint.value.x
      const height = endPoint.y - startPoint.value.y
      context.strokeRect(startPoint.value.x, startPoint.value.y, width, height)
      
    } else if (currentTool.value === 'circle') {
      const radiusX = Math.abs(endPoint.x - startPoint.value.x) / 2
      const radiusY = Math.abs(endPoint.y - startPoint.value.y) / 2
      const centerX = startPoint.value.x + (endPoint.x - startPoint.value.x) / 2
      const centerY = startPoint.value.y + (endPoint.y - startPoint.value.y) / 2
      
      context.beginPath()
      context.ellipse(centerX, centerY, radiusX, radiusY, 0, 0, 2 * Math.PI)
      context.stroke()
    }
    
    context.stroke()
    context.globalAlpha = 1
  }
  
  saveToHistory()
  
  const operationId = generateOperationId()
  const sequence = getNextSequence()
  
  const payload = {
    tool: currentTool.value,
    path: currentPath.value,
    color: currentColor.value,
    strokeWidth: strokeWidth.value,
    opacity: opacity.value,
    page: currentPage.value
  }
  
  queueAndSendOperation(operationId, sequence, 'draw', payload)
}

const queueAndSendOperation = (operationId, sequence, action, payload) => {
  if (confirmedOperations.value.has(operationId)) {
    console.log('Operation already confirmed, skipping:', operationId)
    return
  }
  
  const operation = {
    type: 'whiteboard_action',
    action,
    payload,
    sequence,
    operation_id: operationId,
    timestamp: Date.now()
  }
  
  if (pendingOperations.value.size >= MAX_PENDING_SIZE) {
    const sortedKeys = Array.from(pendingOperations.value.keys())
      .sort((a, b) => {
        const aOp = pendingOperations.value.get(a)
        const bOp = pendingOperations.value.get(b)
        return aOp.timestamp - bOp.timestamp
      })
    
    const removeCount = Math.floor(MAX_PENDING_SIZE * 0.1)
    for (let i = 0; i < removeCount; i++) {
      pendingOperations.value.delete(sortedKeys[i])
    }
  }
  
  pendingOperations.value.set(operationId, {
    ...operation,
    retries: 0,
    status: 'pending'
  })
  
  sendOperation(operation, operationId)
}

const sendOperation = (operation, operationId) => {
  const ws = window.classroomWs
  
  if (ws && ws.isConnected) {
    try {
      ws.send(operation)
      
      if (pendingOperations.value.has(operationId)) {
        const op = pendingOperations.value.get(operationId)
        op.status = 'sent'
        op.sentAt = Date.now()
        pendingOperations.value.set(operationId, op)
      }
      
      if (sentOperations.value.set(operationId, {
        ...operation,
        sentAt: Date.now()
      }))
      
      if (sentOperations.value.size > MAX_CACHE_SIZE) {
        const keys = Array.from(sentOperations.value.keys())
        const removeCount = Math.floor(MAX_CACHE_SIZE / 2)
        for (let i = 0; i < removeCount; i++) {
          sentOperations.value.delete(keys[i])
        }
      }
      
    } catch (e) {
      console.error('Failed to send whiteboard operation:', e)
      markAsFailed(operationId, e.message)
    }
  } else {
    console.log('WebSocket not connected, queuing operation:', operationId)
  }
}

const markAsFailed = (operationId, error) => {
  if (pendingOperations.value.has(operationId)) {
    const op = pendingOperations.value.get(operationId)
    op.status = 'failed'
    op.error = error
    op.lastErrorAt = Date.now()
    pendingOperations.value.set(operationId, op)
    
    failedOperations.value.push({
      ...op,
      operationId
    })
  }
}

const retryFailedOperations = () => {
  const toRetry = failedOperations.value.filter(op => op.retries < MAX_RETRIES)
  const toAbandon = failedOperations.value.filter(op => op.retries >= MAX_RETRIES)
  
  if (toAbandon.length > 0) {
    console.warn(`Abandoning ${toAbandon.length} operations after max retries')
    toAbandon.forEach(op => pendingOperations.value.delete(op.operationId))
  }
  
  failedOperations.value = toAbandon
  
  toRetry.forEach(op => {
    op.retries++
    op.status = 'retrying'
    pendingOperations.value.set(op.operationId, op)
    sendOperation(op, op.operationId)
  })
  
  return toRetry.length
}

const handleRemoteWhiteboardAction = (data) => {
  const { action, payload, sequence, operation_id: operationId, user_id: userId } = data
  
  if (!operationId || confirmedOperations.value.has(operationId)) {
    console.log('Duplicate or invalid operation, skipping:', operationId)
    return
  }
  
  if (sequence && sequence > serverSequence.value + 1) {
    console.log(`Out of order sequence: ${sequence}, expected: ${serverSequence.value + 1}. Requesting sync.`)
    requestWhiteboardSync()
  }
  
  if (sequence) {
    serverSequence.value = Math.max(serverSequence.value, sequence)
  }
  
  confirmedOperations.value.add(operationId)
  
  if (confirmedOperations.value.size > MAX_CACHE_SIZE) {
    const arr = Array.from(confirmedOperations.value)
    confirmedOperations.value = new Set(arr.slice(-MAX_CACHE_SIZE / 2))
  }
  
  applyRemoteAction(action, payload)
}

const applyRemoteAction = (action, payload) => {
  const context = ctx.value
  if (!context) return
  
  if (action === 'draw') {
    const { tool, path, color, strokeWidth: width, opacity: op, page } = payload
    
    if (page && page !== currentPage.value) {
      return
    }
    
    context.save()
    context.strokeStyle = color
    context.lineWidth = width
    context.lineCap = 'round'
    context.lineJoin = 'round'
    context.globalAlpha = op / 100
    
    if (tool === 'pencil' || tool === 'highlighter') {
      if (path && path.length > 1) {
        context.beginPath()
        context.moveTo(path[0].x, path[0].y)
        
        for (let i = 1; i < path.length; i++) {
          context.lineTo(path[i].x, path[i].y)
        }
        
        if (tool === 'highlighter') {
          context.globalCompositeOperation = 'multiply'
        }
        
        context.stroke()
        context.globalCompositeOperation = 'source-over'
      }
    } else if (tool === 'eraser') {
      if (path) {
        const eraserSize = width * 2
        path.forEach(point => {
          context.clearRect(
            point.x - eraserSize / 2,
            point.y - eraserSize / 2,
            eraserSize,
            eraserSize
          )
        })
      }
    } else if (tool === 'line' && path && path.length >= 2) {
      context.beginPath()
      context.moveTo(path[0].x, path[0].y)
      context.lineTo(path[path.length - 1].x, path[path.length - 1].y)
      context.stroke()
    } else if (tool === 'rectangle' && path && path.length >= 2) {
      const width = path[path.length - 1].x - path[0].x
      const height = path[path.length - 1].y - path[0].y
      context.strokeRect(path[0].x, path[0].y, width, height)
    }
    
    context.restore()
    saveToHistory()
  } else if (action === 'lock') {
    classroomStore.whiteboardLocked = payload.locked
  } else if (action === 'clear') {
    const canvas = canvasRef.value
    if (context && canvas) {
      context.fillStyle = bgColor.value
      context.fillRect(0, 0, canvas.width, canvas.height)
      saveToHistory()
    }
  }
}

const requestWhiteboardSync = () => {
  const ws = window.classroomWs
  if (ws && ws.isConnected) {
    ws.send({
      type: 'whiteboard_sync_request',
      client_sequence: serverSequence.value
    })
  }
}

const handleWhiteboardSyncResponse = (data) => {
  const { current_sequence: currentSeq, operations } = data
  
  console.log(`Sync response: current=${currentSeq}, operations=${operations?.length || 0}`)
  
  if (operations && operations.length > 0) {
    isSyncing.value = true
    
    operations
      .sort((a, b) => a.sequence - b.sequence)
      .forEach(op => {
        applyRemoteAction(op.action, op.payload)
        
        if (op.operation_id) {
          confirmedOperations.value.add(op.operation_id)
        }
        
        if (op.sequence > serverSequence.value) {
          serverSequence.value = op.sequence
        }
      })
    
    setTimeout(() => {
      isSyncing.value = false
    }, 500)
  }
  
  if (currentSeq > localSequence.value) {
    localSequence.value = currentSeq
  }
}

const drawArrow = (fromX, fromY, toX, toY) => {
  const context = ctx.value
  if (!context) return
  
  const headLength = 15
  const angle = Math.atan2(toY - fromY, toX - fromX)
  
  context.beginPath()
  context.moveTo(fromX, fromY)
  context.lineTo(toX, toY)
  context.lineTo(
    toX - headLength * Math.cos(angle - Math.PI / 6),
    toY - headLength * Math.sin(angle - Math.PI / 6)
  )
  context.moveTo(toX, toY)
  context.lineTo(
    toX - headLength * Math.cos(angle + Math.PI / 6),
    toY - headLength * Math.sin(angle + Math.PI / 6)
  )
  context.stroke()
}

const onWheel = (e) => {
  e.preventDefault()
}

const onColorChange = () => {
  
}

const onBgColorChange = () => {
  if (canvasRef.value && ctx.value) {
    ctx.value.fillStyle = bgColor.value
    ctx.value.fillRect(0, 0, canvasRef.value.width, canvasRef.value.height)
    saveToHistory()
    
    queueAndSendOperation(generateOperationId(), getNextSequence(), 'background', {
      color: bgColor.value,
      page: currentPage.value
    })
  }
}

const createTextInput = (x, y) => {
  const container = canvasContainerRef.value
  if (!container) return
  
  const input = document.createElement('input')
  input.type = 'text'
  input.className = 'text-input'
  input.style.position = 'absolute'
  input.style.left = x + 'px'
  input.style.top = y + 'px'
  input.style.fontSize = strokeWidth.value + 'px'
  input.style.color = currentColor.value
  input.style.border = 'none'
  input.style.outline = 'none'
  input.style.background = 'transparent'
  input.style.padding = '4px'
  input.placeholder = '输入文字...'
  
  const finishText = () => {
    if (input.value.trim()) {
      const context = ctx.value
      if (context) {
        context.font = `${strokeWidth.value * 4}px Arial`
        context.fillStyle = currentColor.value
        context.globalAlpha = opacity.value / 100
        context.fillText(input.value, x, y + parseInt(input.style.fontSize))
        context.globalAlpha = 1
        saveToHistory()
        
        const operationId = generateOperationId()
        const sequence = getNextSequence()
        
        queueAndSendOperation(operationId, sequence, 'draw', {
          tool: 'text',
          text: input.value,
          x,
          y,
          color: currentColor.value,
          fontSize: strokeWidth.value * 4,
          page: currentPage.value
        })
      }
    }
    input.remove()
  }
  
  input.addEventListener('blur', finishText)
  input.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      finishText()
    }
  })
  
  container.appendChild(input)
  input.focus()
}

const handleImageUpload = (e) => {
  const file = e.target.files[0]
  if (!file) return
  
  const reader = new FileReader()
  reader.onload = (event) => {
    const img = new Image()
    img.onload = () => {
      const context = ctx.value
      if (context && canvasRef.value) {
        const maxWidth = canvasRef.value.width * 0.5
        const maxHeight = canvasRef.value.height * 0.5
        
        let width = img.width
        let height = img.height
        
        if (width > maxWidth) {
          height = (height * maxWidth) / width
          width = maxWidth
        }
        if (height > maxHeight) {
          width = (width * maxHeight) / height
          height = maxHeight
        }
        
        const x = (canvasRef.value.width - width) / 2
        const y = (canvasRef.value.height - height) / 2
        
        context.drawImage(img, x, y, width, height)
        saveToHistory()
        
        const operationId = generateOperationId()
        const sequence = getNextSequence()
        
        queueAndSendOperation(operationId, sequence, 'image', {
          x,
          y,
          width,
          height,
          imageData: event.target.result,
          page: currentPage.value
        })
        
        ElMessage.success('图片插入成功')
      }
    }
    img.src = event.target.result
  }
  reader.readAsDataURL(file)
  
  if (imageInputRef.value) {
    imageInputRef.value.value = ''
  }
}

const triggerImageUpload = () => {
  if (imageInputRef.value) {
    imageInputRef.value.click()
  }
}

const clearCanvas = async () => {
  try {
    await ElMessageBox.confirm('确定要清空当前画布吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    
    const context = ctx.value
    const canvas = canvasRef.value
    if (context && canvas) {
      context.fillStyle = bgColor.value
      context.fillRect(0, 0, canvas.width, canvas.height)
      saveToHistory()
      
      const operationId = generateOperationId()
      const sequence = getNextSequence()
      
      queueAndSendOperation(operationId, sequence, 'clear', {
        page: currentPage.value
      })
      
      ElMessage.success('画布已清空')
    }
  } catch {
    
  }
}

const saveToHistory = () => {
  const canvas = canvasRef.value
  if (!canvas) return
  
  if (historyIndex.value < history.value.length - 1) {
    history.value = history.value.slice(0, historyIndex.value + 1)
  }
  
  const imageData = canvas.toDataURL()
  history.value.push(imageData)
  
  if (history.value.length > maxHistoryLength.value) {
    history.value.shift()
  } else {
    historyIndex.value = history.value.length - 1
  }
}

const undo = () => {
  if (historyIndex.value > 0) {
    historyIndex.value--
    restoreFromHistory()
  }
}

const redo = () => {
  if (historyIndex.value < history.value.length - 1) {
    historyIndex.value++
    restoreFromHistory()
  }
}

const restoreFromHistory = () => {
  const imageData = history.value[historyIndex.value]
  if (!imageData) return
  
  const img = new Image()
  img.onload = () => {
    const context = ctx.value
    const canvas = canvasRef.value
    if (context && canvas) {
      context.clearRect(0, 0, canvas.width, canvas.height)
      context.drawImage(img, 0, 0)
    }
  }
  img.src = imageData
}

const prevPage = () => {
  if (currentPage.value > 1) {
    currentPage.value--
    loadPage(currentPage.value)
  }
}

const nextPage = () => {
  if (currentPage.value < totalPages.value) {
    currentPage.value++
    loadPage(currentPage.value)
  }
}

const addPage = () => {
  totalPages.value++
  currentPage.value = totalPages.value
  clearCanvasWithoutConfirm()
  ElMessage.success(`已创建第 ${totalPages.value} 页`)
}

const loadPage = (pageNum) => {
  clearCanvasWithoutConfirm()
}

const clearCanvasWithoutConfirm = () => {
  const context = ctx.value
  const canvas = canvasRef.value
  if (context && canvas) {
    context.fillStyle = bgColor.value
    context.fillRect(0, 0, canvas.width, canvas.height)
    history.value = []
    historyIndex.value = -1
  }
}

const toggleLock = () => {
  classroomStore.whiteboardLocked = !classroomStore.whiteboardLocked
  
  const operationId = generateOperationId()
  const sequence = getNextSequence()
  
  queueAndSendOperation(operationId, sequence, 'lock', {
    locked: classroomStore.whiteboardLocked
  })
}

const initCanvas = async () => {
  await nextTick()
  
  const canvas = canvasRef.value
  const container = canvasContainerRef.value
  if (!canvas || !container) return
  
  canvas.width = container.clientWidth
  canvas.height = container.clientHeight - 60
  
  ctx.value = canvas.getContext('2d')
  
  const context = ctx.value
  if (context) {
    context.fillStyle = bgColor.value
    context.fillRect(0, 0, canvas.width, canvas.height)
    context.lineCap = 'round'
    context.lineJoin = 'round'
  }
  
  saveToHistory()
  
  const resizeObserver = new ResizeObserver(() => {
    const imageData = canvas.toDataURL()
    
    canvas.width = container.clientWidth
    canvas.height = container.clientHeight - 60
    
    const img = new Image()
    img.onload = () => {
      if (ctx.value) {
        ctx.value.drawImage(img, 0, 0)
      }
    }
    img.src = imageData
  })
  
  resizeObserver.observe(container)
  
  setupWebSocketListeners()
}

const setupWebSocketListeners = () => {
  const checkWebSocket = setInterval(() => {
    const ws = window.classroomWs
    if (ws) {
      clearInterval(checkWebSocket)
      
      ws.on('whiteboard_action', handleRemoteWhiteboardAction)
      
      ws.on('whiteboard_sync_response', handleWhiteboardSyncResponse)
      
      ws.on('connected', () => {
        if (failedOperations.value.length > 0) {
          setTimeout(retryFailedOperations, 1000)
        }
        
        if (pendingOperations.value.size > 0) {
          pendingOperations.value.forEach((op, opId) => {
            if (op.status === 'pending' || op.status === 'failed') {
              sendOperation(op, opId)
            }
          })
        }
      })
      
      ws.on('reconnecting', () => {
        console.log('WebSocket reconnecting...')
      })
      
      ws.on('disconnected', () => {
        console.log('WebSocket disconnected')
      })
    }
  }, 500)
  
  onBeforeUnmount(() => {
    clearInterval(checkWebSocket)
    clearInterval(retryTimer)
  })
}

let retryTimer = null

watch(classroomStore.whiteboardLocked, (locked) => {
  if (locked && currentTool.value !== 'select') {
    currentTool.value = 'select'
    ElMessage.warning('白板已锁定，已切换到选择模式')
  }
})

onMounted(() => {
  initCanvas()
  updateCursor()
  
  retryTimer = setInterval(() => {
    if (failedOperations.value.length > 0) {
      const ws = window.classroomWs
      if (ws && ws.isConnected) {
        retryFailedOperations()
      }
    }
  }, RETRY_INTERVAL)
})

onBeforeUnmount(() => {
  if (retryTimer) {
    clearInterval(retryTimer)
  }
})
</script>

<style scoped>
.whiteboard-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #f5f7fa;
  position: relative;
}

.whiteboard-container.syncing {
  opacity: 0.95;
}

.whiteboard-toolbar {
  display: flex;
  align-items: center;
  padding: 10px 16px;
  background: #fff;
  border-bottom: 1px solid #e4e7ed;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.05);
  flex-wrap: wrap;
  gap: 8px;
}

.toolbar-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.sync-status {
  background: #ecf5ff;
  border-radius: 16px;
  padding: 4px 12px;
  color: #409eff;
}

.sync-icon {
  animation: pulse 1.5s infinite;
}

.sync-icon.syncing {
  animation: spin 1s linear infinite;
}

.pending-count {
  font-size: 12px;
  margin-left: 4px;
}

.stroke-width-control {
  display: flex;
  align-items: center;
  gap: 8px;
}

.stroke-preview {
  border-radius: 50%;
  min-width: 20px;
  min-height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.page-indicator {
  font-size: 14px;
  color: #606266;
  min-width: 60px;
  text-align: center;
}

.whiteboard-canvas-container {
  flex: 1;
  position: relative;
  overflow: hidden;
  background: linear-gradient(45deg, #f0f0f0 25%, transparent 25%),
              linear-gradient(-45deg, #f0f0f0 25%, transparent 25%),
              linear-gradient(45deg, transparent 75%, #f0f0f0 75%),
              linear-gradient(-45deg, transparent 75%, #f0f0f0 75%);
  background-size: 20px 20px;
  background-position: 0 0, 0 10px, 10px -10px, -10px 0px;
}

.whiteboard-canvas {
  position: absolute;
  top: 0;
  left: 0;
  cursor: crosshair;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
}

.locked-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.3);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #fff;
  backdrop-filter: blur(2px);
  z-index: 10;
}

.sync-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(255, 255, 255, 0.8);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #409eff;
  z-index: 15;
}

.sync-overlay .sync-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.locked-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.text-input {
  z-index: 100;
}

:deep(.el-divider--vertical) {
  margin: 0 8px;
}

:deep(.el-color-picker__trigger) {
  border: 1px solid #dcdfe6;
  border-radius: 4px;
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}
</style>
