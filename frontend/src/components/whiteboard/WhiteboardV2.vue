<template>
  <div class="whiteboard-container" :class="{ 'whiteboard-locked': isLocked, 'syncing': syncStats.isSyncing }">
    <div class="whiteboard-status-bar" v-if="syncStats.pendingCount > 0 || syncStats.failedCount > 0">
      <div class="status-item" :class="{ 'warning': syncStats.pendingCount > 0 }">
        <el-icon v-if="syncStats.isSyncing" class="sync-spin"><Loading /></el-icon>
        <span v-else><Upload /></span>
        <span class="status-text">待发送: {{ syncStats.pendingCount }}</span>
      </div>
      <div class="status-item" :class="{ 'error': syncStats.failedCount > 0 }">
        <el-icon><Warning /></el-icon>
        <span class="status-text">失败: {{ syncStats.failedCount }}</span>
        <el-button v-if="syncStats.failedCount > 0" text size="small" @click="retryFailed">重试</el-button>
      </div>
      <div class="status-item">
        <span class="status-text">序列: {{ syncStats.localClock?.lamport || 0 }}</span>
      </div>
    </div>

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
        
        <el-tooltip content="手动同步" placement="top">
          <el-button
            circle
            size="small"
            :type="syncStats.isSyncing ? 'warning' : 'default'"
            @click="manualSync"
          >
            <el-icon :class="{ 'sync-spin': syncStats.isSyncing }"><Refresh /></el-icon>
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
        :style="{ cursor: canvasCursor }"
      ></canvas>
      
      <div v-if="isLocked" class="locked-overlay">
        <el-icon class="locked-icon"><Lock /></el-icon>
        <p>白板已锁定</p>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted, onBeforeUnmount, nextTick, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Pointer, Edit, Minus, Crop, CircleCheck, Right,
  Document, Sunny, Delete, Back, Trash, ArrowLeft,
  ArrowRight, Plus, Picture, Lock, Unlock, Loading,
  Upload, Warning, Refresh
} from '@element-plus/icons-vue'
import { useClassroomStore } from '@/stores/classroom'
import { WhiteboardSynchronizer } from '@/services/whiteboardSync'

const classroomStore = useClassroomStore()

const props = defineProps({
  roomId: {
    type: String,
    required: true
  },
  userId: {
    type: [Number, String],
    required: true
  }
})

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

const history = ref([])
const historyIndex = ref(-1)
const maxHistoryLength = ref(50)

const startPoint = ref({ x: 0, y: 0 })
const currentPath = ref([])
const currentOperationId = ref(null)

const synchronizer = ref(null)
const wsConnected = ref(false)

const syncStats = reactive({
  pendingCount: 0,
  sentCount: 0,
  confirmedCount: 0,
  failedCount: 0,
  isSyncing: false,
  isConnected: false,
  localClock: { sequence: 0, lamport: 0 }
})

const canvasCursor = computed(() => {
  if (isLocked.value) return 'not-allowed'
  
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
  
  return cursorMap[currentTool.value] || 'default'
})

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

const selectTool = (tool) => {
  if (isLocked.value && tool !== 'select') {
    ElMessage.warning('白板已锁定，无法进行绘制')
    return
  }
  currentTool.value = tool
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

const onMouseUp = async (e) => {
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
  
  if (currentPath.value.length > 0 && currentTool.value !== 'select' && currentTool.value !== 'text') {
    const payload = {
      tool: currentTool.value,
      path: [...currentPath.value],
      color: currentColor.value,
      strokeWidth: strokeWidth.value,
      opacity: opacity.value,
      page: currentPage.value
    }
    
    if (synchronizer.value) {
      const operation = await synchronizer.value.submitDrawAction(payload)
      currentOperationId.value = operation.operation_id
    }
    
    saveToHistory()
  }
  
  currentPath.value = []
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

const onBgColorChange = async () => {
  if (canvasRef.value && ctx.value) {
    ctx.value.fillStyle = bgColor.value
    ctx.value.fillRect(0, 0, canvasRef.value.width, canvasRef.value.height)
    saveToHistory()
    
    if (synchronizer.value) {
      await synchronizer.value.submitBackgroundAction(bgColor.value, currentPage.value)
    }
  }
}

const handleImageUpload = (e) => {
  const file = e.target.files[0]
  if (!file) return
  
  const reader = new FileReader()
  reader.onload = (event) => {
    const img = new Image()
    img.onload = async () => {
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
        
        if (synchronizer.value) {
          await synchronizer.value.submitDrawAction({
            tool: 'image',
            x,
            y,
            width,
            height,
            imageData: event.target.result,
            page: currentPage.value
          })
        }
        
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
      
      if (synchronizer.value) {
        await synchronizer.value.submitClearAction(currentPage.value)
      }
      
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
    clearCanvasWithoutConfirm()
  }
}

const nextPage = () => {
  if (currentPage.value < totalPages.value) {
    currentPage.value++
    clearCanvasWithoutConfirm()
  }
}

const addPage = () => {
  totalPages.value++
  currentPage.value = totalPages.value
  clearCanvasWithoutConfirm()
  ElMessage.success(`已创建第 ${totalPages.value} 页`)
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

const toggleLock = async () => {
  classroomStore.whiteboardLocked = !classroomStore.whiteboardLocked
  
  if (synchronizer.value) {
    await synchronizer.value.submitLockAction(classroomStore.whiteboardLocked)
  }
}

const manualSync = async () => {
  if (synchronizer.value && syncStats.isConnected) {
    ElMessage.info('开始同步...')
    await synchronizer.value.opManager.requestSync()
  } else {
    ElMessage.warning('未连接到服务器')
  }
}

const retryFailed = async () => {
  if (synchronizer.value) {
    const count = await synchronizer.value.opManager.retryFailedOperations()
    if (count > 0) {
      ElMessage.info(`正在重试 ${count} 个失败操作`)
    } else {
      ElMessage.info('没有需要重试的操作')
    }
  }
}

const applyRemoteOperation = (operation) => {
  const { action, payload } = operation
  const context = ctx.value
  const canvas = canvasRef.value
  
  if (!context || !canvas) return
  
  if (payload.page && payload.page !== currentPage.value) {
    console.log(`Operation for page ${payload.page}, current page is ${currentPage.value}`)
    return
  }
  
  context.save()
  
  switch (action) {
    case 'draw':
      applyDrawOperation(payload)
      break
      
    case 'clear':
      context.fillStyle = bgColor.value
      context.fillRect(0, 0, canvas.width, canvas.height)
      break
      
    case 'lock':
      classroomStore.whiteboardLocked = payload.locked
      break
      
    case 'background':
      if (payload.color) {
        bgColor.value = payload.color
        context.fillStyle = payload.color
        context.fillRect(0, 0, canvas.width, canvas.height)
      }
      break
  }
  
  context.restore()
  saveToHistory()
}

const applyDrawOperation = (payload) => {
  const { tool, path, color, strokeWidth: width, opacity: op } = payload
  const context = ctx.value
  const canvas = canvasRef.value
  
  if (!context || !path || path.length < 1) return
  
  context.strokeStyle = color || '#000000'
  context.lineWidth = width || 2
  context.lineCap = 'round'
  context.lineJoin = 'round'
  context.globalAlpha = (op || 100) / 100
  
  if (tool === 'pencil' || tool === 'highlighter') {
    if (path.length > 1) {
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
    const eraserSize = (width || 2) * 2
    path.forEach(point => {
      context.clearRect(
        point.x - eraserSize / 2,
        point.y - eraserSize / 2,
        eraserSize,
        eraserSize
      )
    })
  } else if (tool === 'line' && path.length >= 2) {
    context.beginPath()
    context.moveTo(path[0].x, path[0].y)
    context.lineTo(path[path.length - 1].x, path[path.length - 1].y)
    context.stroke()
  } else if (tool === 'rectangle' && path.length >= 2) {
    const rectWidth = path[path.length - 1].x - path[0].x
    const rectHeight = path[path.length - 1].y - path[0].y
    context.strokeRect(path[0].x, path[0].y, rectWidth, rectHeight)
  } else if (tool === 'image') {
    const { x, y, width, height, imageData } = payload
    if (imageData) {
      const img = new Image()
      img.onload = () => {
        context.drawImage(img, x, y, width, height)
        saveToHistory()
      }
      img.src = imageData
    }
  }
  
  context.globalAlpha = 1
}

const initCanvas = async () => {
  await nextTick()
  
  const canvas = canvasRef.value
  const container = canvasContainerRef.value
  if (!canvas || !container) return
  
  canvas.width = container.clientWidth
  canvas.height = container.clientHeight - 100
  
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
    canvas.height = container.clientHeight - 100
    
    const img = new Image()
    img.onload = () => {
      if (ctx.value) {
        ctx.value.drawImage(img, 0, 0)
      }
    }
    img.src = imageData
  })
  
  resizeObserver.observe(container)
}

const initSynchronizer = async () => {
  synchronizer.value = new WhiteboardSynchronizer(props.roomId, props.userId)
  
  synchronizer.value.setApplyOperationCallback(applyRemoteOperation)
  
  await synchronizer.value.init()
  
  synchronizer.value.opManager.on('sync', (event) => {
    if (event.type === 'start') {
      syncStats.isSyncing = true
    } else if (event.type === 'complete') {
      syncStats.isSyncing = false
      if (event.operationCount > 0) {
        ElMessage.success(`同步完成，应用了 ${event.operationCount} 个操作`)
      }
    }
    updateSyncStats()
  })
  
  synchronizer.value.opManager.on('operation', () => {
    updateSyncStats()
  })
  
  synchronizer.value.opManager.on('status', (event) => {
    if (event.type === 'connected') {
      wsConnected.value = true
      syncStats.isConnected = true
    } else if (event.type === 'disconnected') {
      wsConnected.value = false
      syncStats.isConnected = false
    }
    updateSyncStats()
  })
  
  setupWebSocketListeners()
  
  console.log('Whiteboard synchronizer initialized')
}

const updateSyncStats = () => {
  if (synchronizer.value) {
    const stats = synchronizer.value.getStats()
    syncStats.pendingCount = stats.pendingCount
    syncStats.sentCount = stats.sentCount
    syncStats.confirmedCount = stats.confirmedCount
    syncStats.failedCount = stats.failedCount
    syncStats.isConnected = stats.isConnected
    syncStats.isSyncing = stats.isSyncing
    syncStats.localClock = { ...stats.localClock }
  }
}

const setupWebSocketListeners = () => {
  const checkWebSocket = setInterval(() => {
    const ws = window.classroomWs
    if (ws) {
      clearInterval(checkWebSocket)
      
      ws.on('connected', () => {
        console.log('WebSocket connected, notifying synchronizer')
        if (synchronizer.value) {
          synchronizer.value.onConnected()
        }
      })
      
      ws.on('disconnected', () => {
        console.log('WebSocket disconnected')
        if (synchronizer.value) {
          synchronizer.value.onDisconnected()
        }
      })
      
      ws.on('whiteboard_action', (data) => {
        if (synchronizer.value) {
          synchronizer.value.handleWebSocketMessage({
            type: 'whiteboard_action',
            ...data
          })
        }
      })
      
      ws.on('whiteboard_ack', (data) => {
        if (synchronizer.value) {
          synchronizer.value.handleWebSocketMessage({
            type: 'whiteboard_ack',
            ...data
          })
        }
      })
      
      ws.on('whiteboard_sync_response', (data) => {
        if (synchronizer.value) {
          synchronizer.value.handleWebSocketMessage({
            type: 'whiteboard_sync_response',
            ...data
          })
        }
      })
    }
  }, 500)
  
  onBeforeUnmount(() => {
    clearInterval(checkWebSocket)
  })
}

onMounted(() => {
  initCanvas()
  initSynchronizer()
})

onBeforeUnmount(async () => {
  if (synchronizer.value) {
    await synchronizer.value.destroy()
  }
})

watch(
  () => classroomStore.whiteboardLocked,
  (locked) => {
    if (locked) {
      ElMessage.warning('白板已被锁定')
    } else {
      ElMessage.info('白板已解锁')
    }
  }
)
</script>

<style scoped>
.whiteboard-container {
  display: flex;
  flex-direction: column;
  height: 100%;
  background: #f5f7fa;
  position: relative;
}

.whiteboard-status-bar {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 6px 16px;
  background: linear-gradient(90deg, #f0f9eb, #e6f7ff);
  border-bottom: 1px solid #e1e3e8;
  font-size: 12px;
}

.status-item {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #606266;
}

.status-item.warning {
  color: #e6a23c;
}

.status-item.error {
  color: #f56c6c;
}

.status-text {
  font-weight: 500;
}

.sync-spin {
  animation: spin 1s linear infinite;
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
  background: #fff;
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

.locked-icon {
  font-size: 48px;
  margin-bottom: 16px;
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
</style>
