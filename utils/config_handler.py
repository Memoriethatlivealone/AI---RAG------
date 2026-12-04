"""
配置加载中心：统一解析 config/ 目录下的 YAML 配置（YAML 即 k: v 形式的键值对文本），
并以模块级变量向全项目共享四份配置：rag_conf / chroma_conf / prompts_conf / agent_conf。

导入本模块的副作用（import 即执行）：
1. 先调用 load_dotenv 把项目根目录 .env 中的 API Key 等敏感配置注入环境变量；
2. 随后立即读取并解析四份 YAML——配置文件缺失或语法错误会在 import 阶段直接抛错。
"""
import yaml
from dotenv import load_dotenv
from utils.path_tool import get_abs_path

# 在读取配置前先加载项目根目录的 .env（API Key、Base URL 等敏感配置统一放这里）
# override=True：以项目 .env 为准，避免系统里已有的 OPENAI_API_KEY 覆盖项目配置
load_dotenv(get_abs_path(".env"), override=True)


def load_rag_config(config_path: str=get_abs_path("config/rag.yml"), encoding: str="utf-8"):
    """
    读取 RAG 主配置（config/rag.yml：模型名、温度等运行时参数）。

    :param config_path: 配置文件路径；注意默认值在 def 执行时（模块导入时）就求值为绝对路径
    :param encoding: 文件编码
    :return: 解析后的配置字典
    """
    with open(config_path, "r", encoding=encoding) as f:
        # FullLoader：支持完整 YAML 语法，同时拒绝构造任意 Python 对象，比早期的 Loader 安全
        return yaml.load(f, Loader=yaml.FullLoader)


def load_chroma_config(config_path: str=get_abs_path("config/chroma.yml"), encoding: str="utf-8"):
    """
    读取向量库配置（config/chroma.yml：collection 名、持久化目录、检索 k、文本切分参数等）。

    :param config_path: 配置文件路径
    :param encoding: 文件编码
    :return: 解析后的配置字典
    """
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_prompts_config(config_path: str=get_abs_path("config/prompts.yml"), encoding: str="utf-8"):
    """
    读取提示词配置（config/prompts.yml：各提示词文件路径 + 公共模板变量 variables）。

    :param config_path: 配置文件路径
    :param encoding: 文件编码
    :return: 解析后的配置字典
    """
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


def load_agent_config(config_path: str=get_abs_path("config/agent.yml"), encoding: str="utf-8"):
    """
    读取 ReAct 智能体配置（config/agent.yml：工具调用上限、中间件行为等）。

    :param config_path: 配置文件路径
    :param encoding: 文件编码
    :return: 解析后的配置字典
    """
    with open(config_path, "r", encoding=encoding) as f:
        return yaml.load(f, Loader=yaml.FullLoader)


# 模块导入时立即加载四份配置：下游模块直接 from utils.config_handler import rag_conf 使用，
# 实现"配置只解析一次、全局共享同一份字典"；代价是配置有问题时 import 即失败，便于尽早暴露
rag_conf = load_rag_config()
chroma_conf = load_chroma_config()
prompts_conf = load_prompts_config()
agent_conf = load_agent_config()


if __name__ == '__main__':
    # 冒烟自测：直接运行本文件，验证 rag.yml 能正常解析并取到 chat_model_name
    print(rag_conf["chat_model_name"])
