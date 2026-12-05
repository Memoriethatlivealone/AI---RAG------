"""
ReAct 智能体装配模块：项目 Agent 层的核心入口，供 app.py（Streamlit 前端）直接调用。

职责：
- 通过 langchain 的 create_agent 把「模型 + 系统提示词 + 工具列表 + 中间件」组装成
  一个基于 LangGraph 的 ReAct（Reasoning + Acting，思考-行动循环）智能体；
- 对外只暴露 execute_stream 流式接口，屏蔽 LangChain/LangGraph 的调用细节。

导入时的副作用（注意：import 本模块即触发）：
- 导入 model.factory 的 chat_model，触发模型工厂初始化（校验环境变量、加载模型等，
  配置缺失时在 import 阶段即报错，fail-fast）；
- 导入 agent.tools.agent_tools，该模块被导入时会模块级实例化 RagSummarizeService
  （加载 Chroma 向量库、Embedding 模型与 RAG 总结链路），首次 import 开销较大。
"""
from langchain.agents import create_agent
from model.factory import chat_model
from utils.prompt_loader import load_system_prompts
from agent.tools.agent_tools import (rag_summarize, get_weather, get_user_location, get_user_id,
                                     get_current_month, fetch_external_data, fill_context_for_report)
from agent.tools.middleware import monitor_tool, log_before_model, report_prompt_switch


class ReactAgent:
    """ReAct 智能体的封装类：在 __init__ 中一次性完成装配，实例可跨请求复用。

    self.agent 是 create_agent 编译产出的 LangGraph 图对象（CompiledStateGraph），
    内置「调用模型 → 模型决定调工具 → 执行工具 → 再回调模型」的 ReAct 循环。
    """

    def __init__(self):
        """组装并编译 ReAct 智能体。

        create_agent 关键参数说明：
        - model: 由模型工厂统一提供的对话模型实例，负责推理与工具选择；
        - system_prompt: 默认系统提示词；注意它会被 middleware 里的
          @dynamic_prompt（report_prompt_switch）在每次调用模型前动态覆盖，
          因此这里传入的其实是「普通问答场景」的兜底提示词；
        - tools: 暴露给模型的工具列表，模型主要依据各工具 @tool(description=...)
          的措辞来决定何时调用哪个工具；
        - middleware: 三个函数式中间件，按声明顺序织入执行链路——
          monitor_tool 包裹每次工具调用并负责打「报告场景」标记，
          log_before_model 在每次调用模型前打日志，
          report_prompt_switch 在每次拼装提示词前按 runtime.context 动态切换提示词。
        """
        self.agent = create_agent(
            model=chat_model,
            system_prompt=load_system_prompts(),
            tools=[rag_summarize, get_weather, get_user_location, get_user_id,
                   get_current_month, fetch_external_data, fill_context_for_report],
            middleware=[monitor_tool, log_before_model, report_prompt_switch],
        )
#流式执行
    def execute_stream(self, query: str):
        """以流式方式执行智能体，逐 chunk 产出「当前最新消息」的正文。

        :param query: 用户输入的自然语言问题
        :return: 生成器，每次 yield 当前图状态下最后一条消息的正文（末尾补一个换行）

        stream_mode="values" 的含义：图中每执行完一个节点（模型节点、工具节点），
        就向外推送一次完整状态快照（而非 token 级增量），因此取 messages[-1] 即为最新进展。
        注意：中间步骤的 ToolMessage（工具返回内容）正文同样会被 yield 出来；
        app.py 消费时只把最后一个 chunk 存入历史（见 app.py 中的相关注释）。
        """
        input_dict = {
            "messages": [
                {"role": "user", "content": query},
            ]
        }

        # 第三个参数context就是上下文runtime中的信息，就是我们做提示词切换的标记
        # （即 LangGraph 的 runtime.context：这里把「报告场景」开关初始化为 False；
        #  之后由 monitor_tool 中间件检测到 fill_context_for_report 被调用时改写为 True）
        for chunk in self.agent.stream(input_dict, stream_mode="values", context={"report": False}):
            latest_message = chunk["messages"][-1]
            # content 为空说明该消息只是「请求调用工具」的 AIMessage（仅带 tool_calls），
            # 正文尚未产出，直接跳过，避免向前端推送空行
            if latest_message.content:
                yield latest_message.content.strip() + "\n"


if __name__ == '__main__':
    # 本地手动测试入口：不走 Streamlit，直接在终端流式打印一次「报告生成」场景的完整输出
    agent = ReactAgent()

    for chunk in agent.execute_stream("给我生成我的使用报告"):
        print(chunk, end="", flush=True)
