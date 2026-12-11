import { computed, ref } from 'vue'

const STORAGE_KEY = 'zhisaotong-frontend-v1'

/* ---------- 工具函数 ---------- */

function uid() {
  if (window.crypto && typeof window.crypto.randomUUID === 'function') {
    return window.crypto.randomUUID()
  }
  return Date.now() + '-' + Math.random().toString(16).slice(2)
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms))
}

function makeTitle(text) {
  const title = text.replace(/\s+/g, ' ').trim()
  return title.length > 20 ? title.slice(0, 20) + '…' : title || '新对话'
}

/* ---------- 本地持久化 ---------- */

function defaultState() {
  return {
    conversations: [],
    activeId: null,
    theme: document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light'
  }
}

function loadState() {
  const fallback = defaultState()
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (!raw) return fallback

    const data = JSON.parse(raw)
    if (!data || typeof data !== 'object') return fallback

    const conversations = Array.isArray(data.conversations)
      ? data.conversations
          .filter((conv) => conv && typeof conv.id === 'string')
          .map((conv) => {
            const messages = Array.isArray(conv.messages)
              ? conv.messages
                  .filter(
                    (msg) =>
                      msg &&
                      (msg.role === 'user' || msg.role === 'assistant') &&
                      typeof msg.content === 'string'
                  )
                  /* 丢弃刷新前未生成完、且没有任何内容的占位消息 */
                  .filter((msg) => !(msg.role === 'assistant' && !msg.content.trim()))
                  .map((msg) => ({
                    id:
                      typeof msg.id === 'string'
                        ? msg.id
                        : conv.id + '-' + Math.random().toString(16).slice(2),
                    role: msg.role,
                    content: msg.content,
                    at: typeof msg.at === 'number' ? msg.at : Date.now()
                  }))
              : []

            return {
              id: conv.id,
              title: typeof conv.title === 'string' && conv.title ? conv.title : '新对话',
              createdAt: typeof conv.createdAt === 'number' ? conv.createdAt : Date.now(),
              updatedAt: typeof conv.updatedAt === 'number' ? conv.updatedAt : Date.now(),
              messages
            }
          })
      : []

    const theme = data.theme === 'dark' || data.theme === 'light' ? data.theme : fallback.theme
    const activeId =
      typeof data.activeId === 'string' &&
      conversations.some((conv) => conv.id === data.activeId)
        ? data.activeId
        : null

    return { conversations, activeId, theme }
  } catch (err) {
    return fallback
  }
}

/* ---------- 聊天状态 ---------- */

export function useChat() {
  const saved = loadState()

  const conversations = ref(saved.conversations)
  const activeId = ref(saved.activeId)
  const theme = ref(saved.theme)
  const generating = ref(false)

  /* 停止标记不需要响应式，仅供流式循环读取 */
  let stopRequested = false

  document.documentElement.dataset.theme = theme.value

  const activeConversation = computed(
    () => conversations.value.find((conv) => conv.id === activeId.value) || null
  )
  const activeMessages = computed(() => activeConversation.value?.messages ?? [])
  const hasMessages = computed(() => activeMessages.value.length > 0)

  function persist() {
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          conversations: conversations.value,
          activeId: activeId.value,
          theme: theme.value
        })
      )
    } catch (err) {
      /* 隐私模式或存储已满时忽略，不影响当前会话 */
    }
  }

  function toggleTheme() {
    theme.value = theme.value === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = theme.value
    persist()
  }

  function createConversation(title) {
    const conv = {
      id: uid(),
      title: title || '新对话',
      messages: [],
      createdAt: Date.now(),
      updatedAt: Date.now()
    }
    conversations.value.push(conv)
    activeId.value = conv.id
    /* 返回响应式代理，而不是原始对象 */
    return conversations.value[conversations.value.length - 1]
  }

  function startNewChat() {
    if (generating.value) stopRequested = true
    activeId.value = null
    persist()
  }

  function selectConversation(id) {
    if (generating.value) stopRequested = true
    activeId.value = id
    persist()
  }

  function deleteConversation(id) {
    if (generating.value && activeId.value === id) stopRequested = true

    const idx = conversations.value.findIndex((conv) => conv.id === id)
    if (idx === -1) return

    conversations.value.splice(idx, 1)
    if (activeId.value === id) activeId.value = null
    persist()
  }

  function stopGeneration() {
    stopRequested = true
  }

  async function sendMessage(text) {
    const content = (text || '').trim()
    if (!content || generating.value) return

    let conv = activeConversation.value
    if (!conv) conv = createConversation(makeTitle(content))
    if (!conv.title || conv.title === '新对话') conv.title = makeTitle(content)

    conv.messages.push({ id: uid(), role: 'user', content, at: Date.now() })

    const assistantMsg = {
      id: uid(),
      role: 'assistant',
      content: '',
      at: Date.now(),
      streaming: true
    }
    conv.messages.push(assistantMsg)

    /* 从响应式数组里取回代理对象，之后直接修改它才能触发视图更新 */
    const liveMsg = conv.messages[conv.messages.length - 1]

    conv.updatedAt = Date.now()
    generating.value = true
    stopRequested = false
    persist()

    try {
      /* 模拟模型“思考”延迟 */
      await sleep(450)
      if (stopRequested) return

      for await (const chunk of streamAssistantReply(content)) {
        if (stopRequested) break
        liveMsg.content += chunk
      }
    } catch (err) {
      liveMsg.content +=
        (liveMsg.content ? '\n\n' : '') + '抱歉，演示回复生成失败，请刷新页面重试。'
    } finally {
      if (!liveMsg.content.trim()) {
        liveMsg.content = stopRequested ? '（已停止生成）' : '（演示回复为空）'
      }
      liveMsg.streaming = false
      conv.updatedAt = Date.now()
      generating.value = false
      persist()
    }
  }

  return {
    conversations,
    activeId,
    theme,
    generating,
    activeConversation,
    activeMessages,
    hasMessages,
    sendMessage,
    stopGeneration,
    startNewChat,
    selectConversation,
    deleteConversation,
    toggleTheme
  }
}

/* ---------- 本地模拟流式回复 ----------
 * 接入 FastAPI 时替换此函数：调用 POST /api/chat/stream，
 * 按 SSE 逐块读取文本并 yield，其余逻辑不变。
 */
async function* streamAssistantReply(userText) {
  const reply = buildMockReply(userText)
  const chars = Array.from(reply)
  let buffer = ''

  for (let i = 0; i < chars.length; i += 1) {
    buffer += chars[i]
    if (buffer.length >= 3 || /[。！？；\n]/.test(chars[i])) {
      yield buffer
      buffer = ''
      await sleep(16)
    }
  }
  if (buffer) yield buffer
}

function buildMockReply(text) {
  const prefix = '这是前端界面演示，智能体服务尚未接入。\n\n'

  if (text.includes('报告')) {
    return (
      prefix +
      `你希望「${text}」。\n\n接入后端后，这里会走报告生成场景：先通过工具获取用户 ID、当前月份等上下文，` +
      '再由 RAG 检索使用记录并生成完整报告。'
    )
  }

  if (text.includes('选购') || text.includes('怎么选') || text.includes('预算')) {
    return (
      prefix +
      `你问的是：「${text}」\n\n接入后端后，这里会展示基于知识库的选购建议，例如：\n` +
      '· 根据预算和地面材质筛选机型\n' +
      '· 宠物家庭重点关注防缠绕与吸力\n' +
      '· 对比自动集尘、拖布清洗等附加功能'
    )
  }

  if (text.includes('不出水') || text.includes('故障') || text.includes('排查')) {
    return (
      prefix +
      `你问的是：「${text}」\n\n接入后端后，这里会结合故障排除知识库给出排查步骤，例如：\n` +
      '· 检查清水箱水量与安装是否到位\n' +
      '· 清理出水孔与拖布\n' +
      '· 查看 App 是否有对应报错提示'
    )
  }

  return (
    prefix +
    `你刚才问的是：「${text}」\n\n接入后端后，这里将展示「智扫通机器人智能客服」的真实回答：\n` +
    '· 基于本地知识库的 RAG 检索与总结\n' +
    '· 天气、位置、当前时间等工具调用\n' +
    '· 个人使用报告生成'
  )
}