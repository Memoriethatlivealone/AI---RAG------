<script setup>
defineProps({
  messages: { type: Array, required: true }
})
</script>

<template>
  <div id="messages" class="messages">
    <div v-for="msg in messages" :key="msg.id" class="message" :class="msg.role">
      <template v-if="msg.role === 'assistant'">
        <div class="avatar assistant-avatar" aria-hidden="true">智</div>
        <div class="message-content">
          <div class="message-name">智扫通</div>
          <div class="message-text" :class="{ 'is-streaming': msg.streaming && msg.content }">
            <span v-if="msg.streaming && !msg.content" class="typing" aria-label="正在思考">
              <span></span><span></span><span></span>
            </span>
            <span v-else>{{ msg.content }}</span>
          </div>
        </div>
      </template>

      <template v-else>
        <div class="message-content">
          <div class="message-text">{{ msg.content }}</div>
        </div>
        <div class="avatar user-avatar-sm" aria-hidden="true">我</div>
      </template>
    </div>
  </div>
</template>