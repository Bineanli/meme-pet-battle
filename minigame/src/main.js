const BACKEND_URL = 'http://127.0.0.1:8000/api/v1/identify' //'https://your-backend.com/api/v1/identify'

const BG_COLOR = '#2c2c2c'
const TEXT_COLOR = '#ffffff'
const ERROR_COLOR = '#ff4d4f'
const BTN_COLOR = '#4c6fff'
const BTN_HOVER = '#3c5ee8'
const CARD_COLOR = '#3a3a3a'

const canvas = tt.createCanvas()
const ctx = canvas.getContext('2d')
const sys = tt.getSystemInfoSync()

canvas.width = sys.windowWidth
canvas.height = sys.windowHeight

const state = {
  phase: 'home', // home | loading | result | error
  loadingText: '处理中...',
  errorText: '',
  imagePath: '',
  previewImage: null,
  card: null,
  activeButton: null,
}

function centerButtonRect() {
  const w = 220
  const h = 56
  return {
    x: (canvas.width - w) / 2,
    y: (canvas.height - h) / 2,
    w,
    h,
  }
}

function retryButtonRect() {
  const w = 220
  const h = 52
  return {
    x: (canvas.width - w) / 2,
    y: canvas.height - h - 36,
    w,
    h,
  }
}

function inRect(px, py, rect) {
  return px >= rect.x && px <= rect.x + rect.w && py >= rect.y && py <= rect.y + rect.h
}

function drawRoundedRect(x, y, w, h, r, fillColor) {
  ctx.beginPath()
  ctx.moveTo(x + r, y)
  ctx.lineTo(x + w - r, y)
  ctx.arcTo(x + w, y, x + w, y + r, r)
  ctx.lineTo(x + w, y + h - r)
  ctx.arcTo(x + w, y + h, x + w - r, y + h, r)
  ctx.lineTo(x + r, y + h)
  ctx.arcTo(x, y + h, x, y + h - r, r)
  ctx.lineTo(x, y + r)
  ctx.arcTo(x, y, x + r, y, r)
  ctx.closePath()
  ctx.fillStyle = fillColor
  ctx.fill()
}

function drawText(text, x, y, size, align) {
  ctx.fillStyle = TEXT_COLOR
  ctx.font = `${size}px sans-serif`
  ctx.textAlign = align || 'left'
  ctx.fillText(text, x, y)
}

function setError(text) {
  state.phase = 'error'
  state.errorText = text || '请求失败，请稍后重试'
}

function chooseImage() {
  return new Promise((resolve, reject) => {
    tt.chooseImage({
      count: 1,
      sizeType: ['compressed'],
      success: (res) => {
        const paths = res.tempFilePaths || []
        if (!paths.length) {
          reject(new Error('未选择图片'))
          return
        }
        resolve(paths[0])
      },
      fail: (err) => reject(err),
    })
  })
}

function imgSecCheck(path) {
  return new Promise((resolve, reject) => {
    tt.security.imgSecCheck({
      path,
      success: () => resolve(true),
      fail: (err) => reject(err),
    })
  })
}

function uploadImage(path) {
  return new Promise((resolve, reject) => {
    tt.uploadFile({
      url: BACKEND_URL,
      filePath: path,
      name: 'file',
      success: (res) => {
        if (res.statusCode < 200 || res.statusCode >= 300) {
          reject(new Error(`HTTP ${res.statusCode}`))
          return
        }
        try {
          const payload = JSON.parse(res.data || '{}')
          resolve(payload)
        } catch (e) {
          reject(new Error('服务返回非 JSON'))
        }
      },
      fail: (err) => reject(err),
    })
  })
}

function loadPreviewImage(path) {
  return new Promise((resolve, reject) => {
    const img = tt.createImage()
    img.onload = () => resolve(img)
    img.onerror = (err) => reject(err)
    img.src = path
  })
}

function sanitizeCard(data) {
  const required = ['name', 'attack', 'defense', 'speed', 'hp', 'skill', 'rarity', 'emotion']
  for (let i = 0; i < required.length; i += 1) {
    if (!(required[i] in data)) {
      throw new Error(`缺少字段: ${required[i]}`)
    }
  }
  return {
    name: String(data.name),
    attack: clampStat(data.attack),
    defense: clampStat(data.defense),
    speed: clampStat(data.speed),
    hp: clampStat(data.hp),
    skill: String(data.skill),
    rarity: String(data.rarity),
    emotion: String(data.emotion),
  }
}

function clampStat(v) {
  const n = Number(v)
  if (Number.isNaN(n)) return 1
  return Math.max(1, Math.min(100, Math.round(n)))
}

async function runIdentifyFlow() {
  state.phase = 'loading'
  state.loadingText = '选择图片中...'
  state.errorText = ''
  state.card = null

  try {
    const path = await chooseImage()
    state.imagePath = path
    state.loadingText = '内容安全检测中...'
    await imgSecCheck(path)

    state.loadingText = '加载预览中...'
    state.previewImage = await loadPreviewImage(path)

    state.loadingText = 'AI 鉴定中...'
    const payload = await uploadImage(path)
    state.card = sanitizeCard(payload)
    state.phase = 'result'
  } catch (err) {
    const msg = (err && err.errMsg) || (err && err.message) || ''
    if (String(msg).includes('imgSecCheck')) {
      setError('图片违规')
      return
    }
    if (state.loadingText.indexOf('内容安全检测') >= 0) {
      setError('图片违规')
      return
    }
    setError(`请求失败：${msg || '请稍后重试'}`)
  }
}

function resetToHome() {
  state.phase = 'home'
  state.loadingText = '处理中...'
  state.errorText = ''
  state.imagePath = ''
  state.previewImage = null
  state.card = null
  state.activeButton = null
}

function drawHome() {
  drawText('Meme Pet Battle', canvas.width / 2, 140, 32, 'center')
  drawText('上传表情包，生成宠物卡牌', canvas.width / 2, 180, 18, 'center')

  const rect = centerButtonRect()
  drawRoundedRect(rect.x, rect.y, rect.w, rect.h, 12, state.activeButton === 'select' ? BTN_HOVER : BTN_COLOR)
  drawText('选择表情包', canvas.width / 2, rect.y + 36, 24, 'center')
}

function drawLoading() {
  drawHome()
  drawText(state.loadingText, canvas.width / 2, canvas.height / 2 + 92, 18, 'center')
}

function drawError() {
  drawHome()
  ctx.fillStyle = ERROR_COLOR
  ctx.font = '18px sans-serif'
  ctx.textAlign = 'center'
  const text = state.errorText || '发生错误'
  ctx.fillText(text, canvas.width / 2, canvas.height / 2 + 92)
}

function drawImagePreview(startY) {
  if (!state.previewImage) return startY

  const img = state.previewImage
  const maxW = 300
  const scale = Math.min(1, maxW / img.width)
  const w = Math.round(img.width * scale)
  const h = Math.round(img.height * scale)
  const x = (canvas.width - w) / 2
  const y = startY

  ctx.drawImage(img, x, y, w, h)
  return y + h + 20
}

function drawStatBar(label, value, x, y, w, h) {
  ctx.strokeStyle = '#5a5a5a'
  ctx.lineWidth = 1
  ctx.strokeRect(x, y, w, h)

  const fillW = Math.round((w * value) / 100)
  ctx.fillStyle = '#7aa2ff'
  ctx.fillRect(x, y, fillW, h)

  drawText(`${label}  ${value}`, x, y - 8, 14, 'left')
}

function drawCard() {
  drawText('鉴定结果', canvas.width / 2, 50, 24, 'center')

  let y = 70
  y = drawImagePreview(y)

  const cardW = Math.min(canvas.width - 32, 380)
  const cardX = (canvas.width - cardW) / 2
  const cardH = 280
  drawRoundedRect(cardX, y, cardW, cardH, 14, CARD_COLOR)

  const c = state.card
  drawText(c.name, canvas.width / 2, y + 40, 28, 'center')

  drawRoundedRect(cardX + cardW - 98, y + 18, 80, 28, 8, '#865dff')
  drawText(c.rarity, cardX + cardW - 58, y + 38, 16, 'center')

  const barX = cardX + 18
  const barY = y + 82
  const barW = cardW - 36
  const barH = 12
  drawStatBar('攻击', c.attack, barX, barY, barW, barH)
  drawStatBar('防御', c.defense, barX, barY + 38, barW, barH)
  drawStatBar('速度', c.speed, barX, barY + 76, barW, barH)
  drawStatBar('生命', c.hp, barX, barY + 114, barW, barH)

  drawText(`技能：${c.skill}`, barX, barY + 154, 15, 'left')
  drawText(`情绪：${c.emotion}`, barX, barY + 178, 15, 'left')

  const rect = retryButtonRect()
  drawRoundedRect(rect.x, rect.y, rect.w, rect.h, 12, state.activeButton === 'retry' ? BTN_HOVER : BTN_COLOR)
  drawText('重新鉴定', canvas.width / 2, rect.y + 34, 22, 'center')
}

function render() {
  ctx.fillStyle = BG_COLOR
  ctx.fillRect(0, 0, canvas.width, canvas.height)

  if (state.phase === 'home') {
    drawHome()
  } else if (state.phase === 'loading') {
    drawLoading()
  } else if (state.phase === 'result') {
    drawCard()
  } else if (state.phase === 'error') {
    drawError()
  }
}

function tick() {
  render()
  requestAnimationFrame(tick)
}

function onTouchStart(e) {
  const t = e.touches && e.touches[0]
  if (!t) return

  if (state.phase === 'home' || state.phase === 'error') {
    const rect = centerButtonRect()
    state.activeButton = inRect(t.clientX, t.clientY, rect) ? 'select' : null
    return
  }
  if (state.phase === 'result') {
    const rect = retryButtonRect()
    state.activeButton = inRect(t.clientX, t.clientY, rect) ? 'retry' : null
  }
}

function onTouchEnd(e) {
  const t = e.changedTouches && e.changedTouches[0]
  if (!t) return

  if (state.phase === 'loading') return

  if (state.phase === 'home' || state.phase === 'error') {
    const rect = centerButtonRect()
    if (inRect(t.clientX, t.clientY, rect)) {
      state.activeButton = null
      runIdentifyFlow()
      return
    }
  }

  if (state.phase === 'result') {
    const rect = retryButtonRect()
    if (inRect(t.clientX, t.clientY, rect)) {
      state.activeButton = null
      resetToHome()
      return
    }
  }

  state.activeButton = null
}

tt.onTouchStart(onTouchStart)
tt.onTouchEnd(onTouchEnd)

tick()
