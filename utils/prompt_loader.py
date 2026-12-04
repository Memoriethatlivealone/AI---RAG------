"""
提示词加载器：按 prompts.yml 配置的路径读取 prompts/ 目录下的 .txt 提示词模板，
并把模板中的 {占位符} 渲染为实际变量值后返回字符串。

渲染规则：公共变量来自 prompts.yml 的 variables 节，调用方传入的 variables 可覆盖同名变量；
与 str.format 不同，这里用正则手动替换——未提供值的占位符（如 RAG 链运行期才填充的 {input}、
{context}）会原样保留，交给 LangChain 在后续管线中二次填充。

导入副作用：from utils.config_handler import prompts_conf 会触发配置模块的整体加载（读 YAML 与 .env）。
"""
import re
from typing import Any

from utils.config_handler import prompts_conf
from utils.logger_handler import logger
from utils.path_tool import get_abs_path

# 匹配 {name} 占位符：name 须以字母/下划线开头、只含字母数字下划线（与 Python 标识符规则一致）；
# 模块级预编译，避免每次渲染都重复编译正则
_VAR_PATTERN = re.compile(r"\{([a-zA-Z_][a-zA-Z0-9_]*)\}")


def _render_prompt(template: str, variables: dict[str, Any] | None = None) -> str:
    """
    将 prompts.yml 中的默认变量与调用方传入的覆盖变量合并，并安全替换模板占位符。
    未在变量字典中定义的占位符（如 RAG 运行时使用的 {input}、{context}）会原样保留。

    :param template: 提示词模板原文
    :param variables: 本次调用特有的覆盖变量，同名时优先级高于 yaml 公共 variables
    :return: 渲染后的提示词文本
    """
    # dict(...) 先复制一份公共变量再合并：避免 update 污染全局共享的 prompts_conf
    merged_vars: dict[str, Any] = dict(prompts_conf.get("variables") or {})
    if variables:
        merged_vars.update(variables)

    # 没有任何可替换变量时直接返回原文，省一次全量正则扫描
    if not merged_vars:
        return template

    def _replace(match: re.Match[str]) -> str:
        """re.sub 的回调：占位符已定义则替换为变量值（统一转 str），否则返回整个原始匹配即原样保留"""
        key = match.group(1)
        if key in merged_vars:
            return str(merged_vars[key])
        return match.group(0)

    return _VAR_PATTERN.sub(_replace, template)


def _load_prompt_by_key(conf_key: str, func_name: str, label: str, variables: dict[str, Any] | None = None) -> str:
    """
    按配置键读取提示词文件并渲染变量，是三个对外加载函数的统一内部实现。

    :param conf_key: prompts.yml 中记录提示词文件路径的键（如 main_prompt_path）
    :param func_name: 调用方函数名，仅用于日志定位问题来源
    :param label: 提示词的中文名称，仅用于提升日志可读性
    :param variables: 覆盖变量，原样透传给 _render_prompt
    :return: 渲染后的提示词文本
    """
    try:
        # prompts_conf 中的值是项目相对路径（如 prompts/main_prompt.txt），需转成绝对路径再打开
        prompt_path = get_abs_path(prompts_conf[conf_key])
    except KeyError as e:
        # 配置缺键属于部署/配置错误：记 error 后原样上抛，让问题在启动阶段尽早暴露
        logger.error(f"[{func_name}]在yaml配置项中没有{conf_key}配置项")
        raise e

    try:
        with open(prompt_path, "r", encoding="utf-8") as f:
            raw_prompt = f.read()
        return _render_prompt(raw_prompt, variables)
    except Exception as e:
        logger.error(f"[{func_name}]解析{label}出错，{str(e)}")
        raise e


def load_system_prompts(variables: dict[str, Any] | None = None) -> str:
    """
    加载 ReAct 智能体的主系统提示词（prompts.yml 中 main_prompt_path 指向的文件）。

    :param variables: 覆盖变量
    :return: 渲染后的系统提示词
    """
    return _load_prompt_by_key("main_prompt_path", "load_system_prompts", "系统提示词", variables)


def load_rag_prompts(variables: dict[str, Any] | None = None) -> str:
    """
    加载 RAG 总结提示词：检索到的知识片段会交给该模板组织成最终回答。
    模板中的 {input}、{context} 等运行期占位符此处不会被替换，保留给 LangChain 链填充。

    :param variables: 覆盖变量
    :return: 渲染后的 RAG 总结提示词
    """
    return _load_prompt_by_key("rag_summarize_prompt_path", "load_rag_prompts", "RAG总结提示词", variables)


def load_report_prompts(variables: dict[str, Any] | None = None) -> str:
    """
    加载报告生成提示词（扫地机器人使用情况报告与保养建议）。

    :param variables: 覆盖变量
    :return: 渲染后的报告提示词
    """
    return _load_prompt_by_key("report_prompt_path", "load_report_prompts", "报告生成提示词", variables)


if __name__ == '__main__':
    # 冒烟自测：直接运行本文件，验证报告提示词能加载并完成变量渲染
    print(load_report_prompts())
