<template>
  <div class="whiteboard-container" :class="{ 'whiteboard-locked': isLocked }">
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
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, nextTick, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Pointer, Edit, Minus, Crop, CircleCheck, Right,
  Document, Sunny, Delete, Back, Trash, ArrowLeft,
  ArrowRight, Plus, Picture, Lock, Unlock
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

const history = ref([])
const historyIndex = ref(-1)
const maxHistoryLength = ref(50)

const startPoint = ref({ x: 0, y: 0 })
const currentPath = ref([])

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
  broadcastAction('draw', {
    tool: currentTool.value,
    path: currentPath.value,
    color: currentColor.value,
    strokeWidth: strokeWidth.value,
    opacity: opacity.value
  })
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
  broadcastAction('lock', { locked: classroomStore.whiteboardLocked })
}

const broadcastAction = (action, payload) => {
  if (classroomStore.localStream) {
    try {
      if (window.classroomWs) {
        window.classroomWs.send({
          type: 'whiteboard_action',
          action,
          payload
        })
      }
    } catch (e) {
      console.error('Broadcast whiteboard action failed:', e)
    }
  }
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
}

watch(classroomStore.whiteboardLocked, (locked) => {
  if (locked && currentTool.value !== 'select') {
    currentTool.value = 'select'
    ElMessage.warning('白板已锁定，已切换到选择模式')
  }
})

onMounted(() => {
  initCanvas()
  updateCursor()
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
</style>
