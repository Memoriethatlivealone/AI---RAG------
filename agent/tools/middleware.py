"""
Agent 中间件模块：在 create_agent 的执行链路上织入横切（cross-cutting）逻辑。

包含三个函数式中间件（靠 langchain.agents.middleware 提供的装饰器注册）：
- monitor_tool（@wrap_tool_call）：包裹每一次工具调用，记录入参/结果日志，
  并在 fill_context_for_report 被调用时把 runtime.context["report"] 置为 True；
- log_before_model（@before_model）：每次调用大模型前，打印消息数量与最后一条消息；
- report_prompt_switch（@dynamic_prompt）：每次拼装模型提示词前，按
  runtime.context["report"] 动态返回「报告生成提示词」或「默认系统提示词」。

「报告场景提示词切换」完整链路：
模型调用 fill_context_for_report 工具
→ monitor_tool 捕获该次调用，将 runtime.context["report"] 置为 True
→ 下一轮（及之后每轮）拼装提示词时，report_prompt_switch 读到 True，返回报告提示词。
"""
from typing import Callable
from utils.prompt_loader import load_system_prompts, load_report_prompts
from langchain.agents import AgentState
from langchain.agents.middleware import wrap_tool_call, before_model, dynamic_prompt, ModelRequest
from langchain.tools.tool_node import ToolCallRequest
from langchain_core.messages import ToolMessage
from langgraph.runtime import Runtime
from langgraph.types import Command
from utils.logger_handler import logger


@wrap_tool_call
def monitor_tool(
        # 请求的数据封装
        request: ToolCallRequest,
        # 执行的函数本身
        handler: Callable[[ToolCallRequest], ToolMessage | Command],
) -> ToolMessage | Command:             # 工具执行的监控
    """工具调用监控中间件：日志记录 + 「报告场景」打标。

    @wrap_tool_call 让本函数包裹每一次工具执行：框架先把工具调用封装成
    ToolCallRequest 传进来，由本函数决定何时（以及是否）调用 handler 真正执行，
    因此可以在执行前后插入日志、改参、缓存、短路等任意切面逻辑。

    :param request: 工具调用请求封装；request.tool_call 含工具名与入参，
                    request.runtime 可访问本次运行的上下文（context）
    :param handler: 真正执行工具本体的回调，必须调用它（或显式短路）工具才会执行
    :return: 工具执行结果（ToolMessage）或修改图状态的指令（Command）
    """
    logger.info(f"[tool monitor]执行工具：{request.tool_call['name']}")
    logger.info(f"[tool monitor]传入参数：{request.tool_call['args']}")

    try:
        result = handler(request)
        logger.info(f"[tool monitor]工具{request.tool_call['name']}调用成功")

        # 模型调用 fill_context_for_report 即代表进入「报告生成」场景：
        # 直接改写本次运行的 runtime.context，该标记在同一轮运行内持续生效，
        # 之后每次拼装模型提示词时都会被 report_prompt_switch 读到
        if request.tool_call['name'] == "fill_context_for_report":
            request.runtime.context["report"] = True

        return result
    except Exception as e:
        logger.error(f"工具{request.tool_call['name']}调用失败，原因：{str(e)}")
        # 记录后原样抛出：让框架按「工具调用失败」的标准流程处理（模型会收到错误信息）
        raise e


@before_model
def log_before_model(
        state: AgentState,          # 整个Agent智能体中的状态记录
        runtime: Runtime,           # 记录了整个执行过程中的上下文信息
):         # 在模型执行前输出日志
    """模型调用前的日志中间件。

    @before_model 注册的钩子会在「每一次」调用大模型之前触发——ReAct 的一轮
    「思考-行动」循环可能多次调用模型，因此该日志在一次提问中会重复出现。

    :param state: 当前 Agent 状态，核心是其 messages 消息列表
    :param runtime: 本次运行的运行时（含 context 等），本函数只读不改
    :return: None 表示不修改状态；若返回 dict，框架会按它合并更新状态
    """
    logger.info(f"[log_before_model]即将调用模型，带有{len(state['messages'])}条消息。")

    # 只打最后一条消息的类型与正文，便于追踪 ReAct 每一步实际喂给模型的输入
    logger.debug(f"[log_before_model]{type(state['messages'][-1]).__name__} | {state['messages'][-1].content.strip()}")

    # 返回 None：仅观察、不干预状态
    return None


@dynamic_prompt                 # 每一次在生成提示词之前，调用此函数
def report_prompt_switch(request: ModelRequest):     # 动态切换提示词
    """动态提示词中间件：按场景为模型选择系统提示词。

    @dynamic_prompt 让本函数在「每次准备调用模型、拼装提示词」之前执行，
    返回值将直接作为本次调用的系统提示词，从而实现同一会话内的提示词热切换
    （覆盖 create_agent 时传入的静态 system_prompt）。

    :param request: 模型请求封装，通过 request.runtime.context 读取场景标记
    :return: 本次模型调用要使用的系统提示词文本
    """
    # 读取 monitor_tool 写入的标记；缺省 False = 普通客服问答场景
    is_report = request.runtime.context.get("report", False)
    if is_report:               # 是报告生成场景，返回报告生成提示词内容
        return load_report_prompts()

    return load_system_prompts()
