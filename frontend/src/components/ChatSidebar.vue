<script setup>
import { computed } from 'vue'

const props = defineProps({
  conversations: { type: Array, required: true },
  activeId: { type: String, default: null },
  theme: { type: String, default: 'light' }
})

defineEmits(['select', 'delete', 'new-chat', 'toggle-theme', 'close'])

const sortedConversations = computed(() =>
  [...props.conversations].sort((a, b) => b.updatedAt - a.updatedAt)
)

const isDark = computed(() => props.theme === 'dark')
</script>

<template>
  <aside id="sidebar" class="sidebar" aria-label="会话列表">
    <div class="sidebar-top">
      <div class="brand">
        <span class="brand-logo" aria-hidden="true">智</span>
        <span class="brand-name">智扫通</span>
      </div>
      <button
        id="closeSidebarBtn"
        class="icon-btn sidebar-close"
        type="button"
        aria-label="关闭侧边栏"
        @click="$emit('close')"
      >
        <svg
          viewBox="0 0 24 24"
          width="18"
          height="18"
          fill="none"
          stroke="currentColor"
          stroke-width="2"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <path d="M18 6 6 18M6 6l12 12" />
        </svg>
      </button>
    </div>

    <button id="newChatBtn" class="new-chat-btn" type="button" @click="$emit('new-chat')">
      <svg
        viewBox="0 0 24 24"
        width="18"
        height="18"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        aria-hidden="true"
      >
        <path d="M12 5v14M5 12h14" />
      </svg>
      <span>新对话</span>
    </button>

    <div class="conversation-section">
      <p class="section-label">对话记录</p>
      <nav id="conversationList" class="conversation-list" aria-label="历史对话">
        <p v-if="!sortedConversations.length" class="conversation-empty">
          暂无对话，点击上方「新对话」开始。
        </p>
        <div
          v-for="conv in sortedConversations"
          :key="conv.id"
          class="conversation-item"
          :class="{ active: conv.id === activeId }"
          role="button"
          tabindex="0"
          @click="$emit('select', conv.id)"
          @keydown.enter.self.prevent="$emit('select', conv.id)"
          @keydown.space.self.prevent="$emit('select', conv.id)"
        >
          <span class="conversation-title">{{ conv.title || '新对话' }}</span>
          <button
            class="conv-delete"
            type="button"
            aria-label="删除对话"
            @click.stop="$emit('delete', conv.id)"
          >
            <svg
              viewBox="0 0 24 24"
              width="14"
              height="14"
              fill="none"
              stroke="currentColor"
              stroke-width="2"
              stroke-linecap="round"
              stroke-linejoin="round"
              aria-hidden="true"
            >
              <path d="M3 6h18" />
              <path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2" />
              <path d="m19 6-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6" />
              <path d="M10 11v6M14 11v6" />
            </svg>
          </button>
        </div>
      </nav>
    </div>

    <div class="sidebar-footer">
      <button
        id="themeToggle"
        class="theme-toggle"
        type="button"
        :aria-label="isDark ? '切换为浅色模式' : '切换为深色模式'"
        @click="$emit('toggle-theme')"
      >
        <span class="theme-icon" aria-hidden="true">
          <svg
            class="icon-moon"
            viewBox="0 0 24 24"
            width="18"
            height="18"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z" />
          </svg>
          <svg
            class="icon-sun"
            viewBox="0 0 24 24"
            width="18"
            height="18"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41" />
          </svg>
        </span>
        <span class="theme-label">{{ isDark ? '浅色模式' : '深色模式' }}</span>
      </button>

      <div class="user-card">
        <span class="user-avatar" aria-hidden="true">我</span>
        <div class="user-meta">
          <span class="user-name">本地演示用户</span>
          <span class="user-sub">前端演示 · 未接入后端</span>
        </div>
      </div>
    </div>
  </aside>
</template>