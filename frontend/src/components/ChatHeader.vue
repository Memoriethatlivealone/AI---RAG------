<script setup>
defineEmits(['open-sidebar'])
</script>

<template>
  <header class="chat-header">
    <button
      id="menuBtn"
      class="icon-btn menu-btn"
      type="button"
      aria-label="打开侧边栏"
      @click="$emit('open-sidebar')"
    >
      <svg
        viewBox="0 0 24 24"
        width="20"
        height="20"
        fill="none"
        stroke="currentColor"
        stroke-width="2"
        stroke-linecap="round"
        aria-hidden="true"
      >
        <path d="M4 7h16M4 12h16M4 17h16" />
      </svg>
    </button>

    <div class="model-pill">
      <span class="model-dot" aria-hidden="true"></span>
      <span class="model-name">智扫通智能客服</span>
      <span class="model-tag">RAG · Agent</span>
    </div>
  </header>
</template>