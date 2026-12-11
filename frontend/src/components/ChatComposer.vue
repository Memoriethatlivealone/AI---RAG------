<script setup>
import { computed, nextTick, onMounted, ref } from 'vue'

const props = defineProps({
  generating: { type: Boolean, default: false }
})

const emit = defineEmits(['send', 'stop'])

const draft = ref('')
const inputEl = ref(null)

const sendDisabled = computed(() => !props.generating && !draft.value.trim())

function autoResize() {
  const el = inputEl.value
  if (!el) return
  el.style.height = 'auto'
  el.style.height = Math.min(el.scrollHeight, 200) + 'px'
}

function submit() {
  if (props.generating) {
    emit('stop')
    return
  }
  const text = draft.value.trim()
  if (!text) return

  emit('send', text)
  draft.value = ''
  nextTick(autoResize)
}

function onKeydown(event) {
  /* 中文输入法组合输入期间不触发发送 */
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
    event.preventDefault()
    submit()
  }
}

onMounted(() => {
  if (window.matchMedia('(min-width: 900px)').matches) {
    inputEl.value?.focus()
  }
})
</script>

<template>
  <footer class="composer-wrap">
    <form id="composer" class="composer" autocomplete="off" @submit.prevent="submit">
      <label class="sr-only" for="input">输入消息</label>
      <textarea
        id="input"
        ref="inputEl"
        v-model="draft"
        rows="1"
        placeholder="给智扫通发送消息"
        maxlength="4000"
        @input="autoResize"
        @keydown="onKeydown"
      ></textarea>

      <div class="composer-bar">
        <span class="composer-hint">Enter 发送 · Shift + Enter 换行</span>
        <button
          id="sendBtn"
          class="send-btn"
          :class="{ 'is-stop': generating }"
          type="submit"
          :aria-label="generating ? '停止生成' : '发送'"
          :disabled="sendDisabled"
        >
          <svg
            class="icon-send"
            viewBox="0 0 24 24"
            width="18"
            height="18"
            fill="none"
            stroke="currentColor"
            stroke-width="2.2"
            stroke-linecap="round"
            stroke-linejoin="round"
            aria-hidden="true"
          >
            <path d="M12 19V5" />
            <path d="m5 12 7-7 7 7" />
          </svg>
          <svg
            class="icon-stop"
            viewBox="0 0 24 24"
            width="16"
            height="16"
            fill="currentColor"
            aria-hidden="true"
          >
            <rect x="6" y="6" width="12" height="12" rx="2" />
          </svg>
        </button>
      </div>
    </form>

    <p class="disclaimer">内容由 AI 生成，仅供参考。当前为前端演示，未接入后端服务。</p>
  </footer>
</template>