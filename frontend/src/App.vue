<script setup>
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import ChatSidebar from './components/ChatSidebar.vue'
import ChatHeader from './components/ChatHeader.vue'
import WelcomeScreen from './components/WelcomeScreen.vue'
import MessageList from './components/MessageList.vue'
import ChatComposer from './components/ChatComposer.vue'
import { useChat } from './composables/useChat'

const {
  conversations,
  activeId,
  theme,
  generating,
  activeMessages,
  hasMessages,
  sendMessage,
  stopGeneration,
  startNewChat,
  selectConversation,
  deleteConversation,
  toggleTheme
} = useChat()

const sidebarOpen = ref(false)
const chatBody = ref(null)

/* 移动端抽屉样式由 body.sidebar-open 驱动 */
watch(sidebarOpen, (open) => {
  document.body.classList.toggle('sidebar-open', open)
})

function openSidebar() {
  sidebarOpen.value = true
}

function closeSidebar() {
  sidebarOpen.value = false
}

function onSelect(id) {
  selectConversation(id)
  closeSidebar()
}

function onNewChat() {
  startNewChat()
  closeSidebar()
}

function isNearBottom() {
  const el = chatBody.value
  if (!el) return true
  return el.scrollHeight - el.scrollTop - el.clientHeight < 120
}

function scrollToBottom(force = false) {
  const el = chatBody.value
  if (el && (force || isNearBottom())) el.scrollTop = el.scrollHeight
}

/* 切换会话：强制滚到底部 */
watch(activeId, async () => {
  await nextTick()
  scrollToBottom(true)
})

/* 消息数量变化（发送/删除）：强制滚到底部 */
watch(
  () => activeMessages.value.length,
  async () => {
    await nextTick()
    scrollToBottom(true)
  }
)

/* 流式内容增长：只有原本就在底部附近才跟随 */
watch(
  () => activeMessages.value[activeMessages.value.length - 1]?.content ?? '',
  async () => {
    const wasNear = isNearBottom()
    await nextTick()
    if (wasNear) scrollToBottom(true)
  }
)

onMounted(async () => {
  await nextTick()
  scrollToBottom(true)
})

onBeforeUnmount(() => {
  document.body.classList.remove('sidebar-open')
})
</script>

<template>
  <div class="app">
    <ChatSidebar
      :conversations="conversations"
      :active-id="activeId"
      :theme="theme"
      @select="onSelect"
      @delete="deleteConversation"
      @new-chat="onNewChat"
      @toggle-theme="toggleTheme"
      @close="closeSidebar"
    />

    <div
      id="sidebarOverlay"
      class="sidebar-overlay"
      :hidden="!sidebarOpen"
      @click="closeSidebar"
    ></div>

    <main class="chat">
      <ChatHeader @open-sidebar="openSidebar" />

      <section id="chatBody" ref="chatBody" class="chat-body">
        <WelcomeScreen v-if="!hasMessages" @pick="sendMessage" />
        <MessageList v-else :messages="activeMessages" />
      </section>

      <ChatComposer :generating="generating" @send="sendMessage" @stop="stopGeneration" />
    </main>
  </div>
</template>