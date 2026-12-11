# 智扫通 · 智能客服前端（Vue 3）

仿 DeepSeek 风格的聊天界面，技术栈 **Vue 3 + Vite**，目前是纯前端演示，尚未接入后端。

## 运行

```bash
cd frontend
npm install
npm run dev
```

访问 <http://localhost:5173>（Vite 默认端口；本项目的 `vite.config.js` 也指定了 5173）。

生产构建与本地预览：

```bash
npm run build
npm run preview
```

## 目录结构

```
frontend/
├── index.html                 # Vite 入口，含主题预加载脚本
├── vite.config.js
├── package.json
├── public/favicon.svg
└── src/
    ├── main.js                # createApp
    ├── App.vue                # 整体布局、滚动跟随、侧边栏开关
    ├── style.css              # 全局样式（浅色/深色主题、响应式）
    ├── components/
    │   ├── ChatSidebar.vue    # 侧边栏：会话列表、新建/删除、主题切换
    │   ├── ChatHeader.vue     # 顶部模型标识
    │   ├── WelcomeScreen.vue  # 欢迎页与推荐问题卡片
    │   ├── MessageList.vue    # 消息列表、思考中动画、流式光标
    │   └── ChatComposer.vue   # 输入框、发送/停止按钮
    └── composables/
        └── useChat.js         # 会话状态、localStorage、流式回复模拟
```

## 功能

- 左侧会话列表：新建对话、切换对话、删除对话
- 对话历史保存在浏览器 `localStorage`，刷新不丢失
- 流式打字机效果、思考中动画、停止生成
- 推荐问题卡片、自动增高输入框
- Enter 发送 / Shift + Enter 换行（兼容中文输入法）
- 深色 / 浅色主题切换，移动端自适应（侧边栏抽屉）

## 当前状态

**尚未接入后端。** 回复由 `src/composables/useChat.js` 中的
`streamAssistantReply()` / `buildMockReply()` 本地模拟生成，用于验证界面与交互。

## 接入 FastAPI 的位置

只需替换 `src/composables/useChat.js` 里的 `streamAssistantReply()`：

```js
// 目标：POST /api/chat/stream，按 SSE 逐块读取文本并 yield
// 会话管理、流式渲染、停止生成等逻辑保持不变
```

后端的流式接口对应项目根目录的 `agent/react_agent.py` 中 `ReactAgent.execute_stream()`。
开发阶段可在 `vite.config.js` 里配置 `server.proxy` 转发 `/api` 到 FastAPI，避免跨域。