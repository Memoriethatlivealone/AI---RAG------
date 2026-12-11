<script setup>
defineEmits(['pick'])

const suggestions = [
  {
    title: '选购建议',
    desc: '预算 3000 元、家里有宠物，怎么选？',
    prompt: '预算 3000 元左右、家里养猫，扫地机器人应该怎么选？'
  },
  {
    title: '故障排查',
    desc: '拖地不出水，可能是什么原因？',
    prompt: '扫拖一体机器人拖地时不出水了，可能是什么原因？应该怎么排查？'
  },
  {
    title: '使用报告',
    desc: '汇总使用情况，生成个人报告',
    prompt: '帮我生成我的扫地机器人使用报告'
  },
  {
    title: '维护保养',
    desc: '日常维护需要注意哪些细节？',
    prompt: '扫地机器人日常需要做哪些维护保养？'
  }
]
</script>

<template>
  <div id="welcomeScreen" class="welcome">
    <div class="welcome-logo" aria-hidden="true">智</div>
    <h1>有什么可以帮您？</h1>
    <p class="welcome-sub">扫地机器人的选购、使用、故障排查，都可以问我。</p>

    <div id="suggestions" class="suggestions">
      <button
        v-for="item in suggestions"
        :key="item.title"
        class="suggestion-card"
        type="button"
        :data-prompt="item.prompt"
        @click="$emit('pick', item.prompt)"
      >
        <span class="suggestion-title">{{ item.title }}</span>
        <span class="suggestion-desc">{{ item.desc }}</span>
      </button>
    </div>
  </div>
</template>