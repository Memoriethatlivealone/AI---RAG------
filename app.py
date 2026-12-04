"""Streamlit 应用入口：「智扫通机器人智能客服」的 Web 对话页面。

在项目中的位置：
- 由 `streamlit run app.py` 启动，是整个应用的 UI 层；
- 通过 agent/react_agent.py 的 ReactAgent 调用 ReAct 智能体（内部串联 LLM、
  RAG 检索与工具调用），把流式回答渲染到聊天界面。

运行机制说明（Streamlit 的执行模型）：
- 用户每次交互（输入消息、点击控件）都会从头重跑整个脚本（rerun），
  因此页面状态（智能体实例、历史消息）必须放进 st.session_state 才能跨 rerun 保留；
- 回答采用流式输出 + 逐字符 sleep 的方式模拟「打字机」效果。

导入时的副作用：import agent.react_agent 会连带加载模型工厂（model/factory.py），
进而校验环境变量并加载本地嵌入模型——缺失时在本文件首行 import 阶段即抛错。
"""
import time

import streamlit as st
from agent.react_agent import ReactAgent

# 标题
st.title("智扫通机器人智能客服")
st.divider()

# 智能体实例放进 session_state：每次 rerun 都会重跑脚本，若不加判断会反复重建 ReactAgent，
# 导致对话记忆（以及加载好的模型）在每轮交互后丢失
if "agent" not in st.session_state:
    st.session_state["agent"] = ReactAgent()

# 聊天历史列表，元素为 {"role": ..., "content": ...}，同样需跨 rerun 持久化
if "message" not in st.session_state:
    st.session_state["message"] = []

# 每次 rerun 都按历史记录重放全部消息——Streamlit 不保留已渲染的组件，必须脚本自己重建 UI
for message in st.session_state["message"]:
    st.chat_message(message["role"]).write(message["content"])

# 用户输入提示词
# st.chat_input 渲染页面底部的输入框：无输入时返回 None，用户提交后返回输入文本并触发一次 rerun
prompt = st.chat_input()

if prompt:
    # 先把用户消息渲染出来并存入历史（本轮 rerun 内历史回放发生在上方，新消息需手动补渲染）
    st.chat_message("user").write(prompt)
    st.session_state["message"].append({"role": "user", "content": prompt})

    response_messages = []
    with st.spinner("智能客服思考中..."):
        res_stream = st.session_state["agent"].execute_stream(prompt)

        def capture(generator, cache_list):
            """包装智能体的流式输出：边消费边缓存，并把 chunk 拆成单字符 yield。

            :param generator: ReactAgent.execute_stream 返回的生成器，每次 yield 一个文本 chunk
            :param cache_list: 外部列表，用于按 chunk 缓存完整回答（write_stream 消费生成器时顺便收集）
            :return: 逐字符产出的生成器，交给 st.write_stream 渲染
            """

            for chunk in generator:
                cache_list.append(chunk)

                # 逐字符 sleep 实现「打字机」效果：让回答看起来是一个字一个字打出来的
                for char in chunk:
                    time.sleep(0.01)
                    yield char

        # write_stream 消费生成器并增量渲染；spinner 在流结束前一直转圈
        st.chat_message("assistant").write_stream(capture(res_stream, response_messages))
        # 注意：这里只把最后一个 chunk 存入历史（response_messages[-1]），
        # 若 execute_stream 的完整回答由多个 chunk 组成，历史里保存的将不是完整回答。
        st.session_state["message"].append({"role": "assistant", "content": response_messages[-1]})
        # 主动触发 rerun：本轮的 spinner 上下文已结束，rerun 后由顶部历史回放重绘干净页面，
        # 同时把刚存入的 assistant 消息通过回放渲染出来
        st.rerun()
