"""
Agent 工具集模块：定义 ReAct 智能体可调用的全部工具（由 agent/react_agent.py 装配）。

工具按性质分三类：
- 真实工具：rag_summarize（走「向量检索 + 模型总结」的 RAG 链路）、
  fetch_external_data（读取外部 CSV 中的用户使用记录）；
- Mock 工具（教学演示用，返回写死或随机的数据，不接真实外部系统）：
  get_weather、get_user_location、get_user_id、get_current_month；
- fill_context_for_report：不产出业务数据，仅作为「进入报告场景」的信号，
  真正的开关逻辑在中间件里（见 agent/tools/middleware.py）。

每个工具都用 @tool(description=...) 装饰：description 会进入工具 schema 暴露给模型，
是模型判断「何时调用哪个工具」的主要依据，其措辞直接影响工具调用的准确率。

导入时的副作用：模块级实例化 RagSummarizeService（加载 Chroma 向量库、
Embedding 模型并初始化 RAG 总结链路），首次 import 本模块开销较大。
"""

import os
from utils.logger_handler import logger
from langchain_core.tools import tool
from rag.rag_service import RagSummarizeService
import random
from utils.config_handler import agent_conf
from utils.path_tool import get_abs_path

# 模块级单例：import 本模块即初始化 RAG 服务（含向量库加载），之后各工具函数共享该实例
rag = RagSummarizeService()

# Mock 数据池：预置的用户 ID / 月份，供 Mock 工具随机抽取，用来模拟真实系统的返回值
user_ids = [
    "1001",
    "1002",
    "1003",
    "1004",
    "1005",
    "1006",
    "1007",
    "1008",
    "1009",
    "1010",
]
month_arr = [
    "2025-01",
    "2025-02",
    "2025-03",
    "2025-04",
    "2025-05",
    "2025-06",
    "2025-07",
    "2025-08",
    "2025-09",
    "2025-10",
    "2025-11",
    "2025-12",
]

# 外部数据内存缓存：{user_id: {月份: {指标...}}}，由 generate_external_data 惰性填充一次
external_data = {}


# description 会写进工具 schema 暴露给模型，相当于模型选择工具时读到的「说明书」
@tool(description="从向量存储中检索参考资料")
def rag_summarize(query: str) -> str:
    """RAG 检索总结工具：先在向量库检索参考资料，再交给模型总结后返回。

    :param query: 检索问题，由模型从用户提问中提炼后传入
    :return: 结合检索到的资料生成的自然语言回答
    """
    return rag.rag_summarize(query)


@tool(description="获取指定城市的天气，以消息字符串的形式返回")
def get_weather(city: str) -> str:
    """Mock 天气工具：除拼接城市名外，天气内容写死，不访问真实天气接口。

    :param city: 城市名
    :return: 固定的天气描述字符串
    """
    return f"城市{city}天气为晴天，气温26摄氏度，空气湿度50%，南风1级，AQI21，最近6小时降雨概率极低"


@tool(description="获取用户所在城市的名称，以纯字符串形式返回")
def get_user_location() -> str:
    """Mock 定位工具：从候选城市中随机返回一个。

    :return: 城市名字符串（深圳 / 合肥 / 杭州 之一）
    """
    return random.choice(["深圳", "合肥", "杭州"])


@tool(description="获取用户的ID，以纯字符串形式返回")
def get_user_id() -> str:
    """Mock 工具：从预置用户 ID 池中随机返回一个。

    :return: 用户 ID 字符串（如 "1001"）
    """
    return random.choice(user_ids)


@tool(description="获取当前月份，以纯字符串形式返回")
def get_current_month() -> str:
    """Mock 工具：从 2025 年 12 个月份中随机返回一个。

    :return: 形如 "2025-01" 的月份字符串
    """
    return random.choice(month_arr)


def generate_external_data():
    """
    惰性加载外部数据文件（CSV）到内存缓存 external_data，加载完成后的目标数据结构如下：

    {
        "user_id": {
            "month" : {"特征": xxx, "效率": xxx, ...}
            "month" : {"特征": xxx, "效率": xxx, ...}
            "month" : {"特征": xxx, "效率": xxx, ...}
            ...
        },
        "user_id": {
            "month" : {"特征": xxx, "效率": xxx, ...}
            "month" : {"特征": xxx, "效率": xxx, ...}
            "month" : {"特征": xxx, "效率": xxx, ...}
            ...
        },
        "user_id": {
            "month" : {"特征": xxx, "效率": xxx, ...}
            "month" : {"特征": xxx, "效率": xxx, ...}
            "month" : {"特征": xxx, "效率": xxx, ...}
            ...
        },
        ...
    }
    :return:
    """
    # 缓存非空说明已加载过：保证整个进程只读一次文件（惰性加载）
    if not external_data:
        # 数据文件路径来自 config/agent.yml 的 external_data_path 配置项
        external_data_path = get_abs_path(agent_conf["external_data_path"])

        if not os.path.exists(external_data_path):
            raise FileNotFoundError(f"外部数据文件{external_data_path}不存在")

        with open(external_data_path, "r", encoding="utf-8") as f:
            # readlines()[1:]：跳过首行表头（"用户ID","特征",...）
            for line in f.readlines()[1:]:
                # 简易 CSV 解析：按逗号切分后逐字段去掉两侧双引号
                # （注意：字段内容里若再出现英文逗号会切错位，本项目的教学数据已规避）
                arr: list[str] = line.strip().split(",")

                user_id: str = arr[0].replace('"', "")
                feature: str = arr[1].replace('"', "")
                efficiency: str = arr[2].replace('"', "")
                consumables: str = arr[3].replace('"', "")
                comparison: str = arr[4].replace('"', "")
                time: str = arr[5].replace('"', "")

                if user_id not in external_data:
                    external_data[user_id] = {}

                # 以「用户ID → 月份」两级索引组织，与 fetch_external_data 的查询入参一一对应
                external_data[user_id][time] = {
                    "特征": feature,
                    "效率": efficiency,
                    "耗材": consumables,
                    "对比": comparison,
                }


@tool(
    description="从外部系统中获取指定用户在指定月份的使用记录，以纯字符串形式返回， 如果未检索到返回空字符串"
)
def fetch_external_data(user_id: str, month: str) -> str:
    """查询指定用户在指定月份的使用记录。

    :param user_id: 用户 ID（对话中通常先由 get_user_id 工具拿到）
    :param month: 月份，形如 "2025-01"
    :return: 该用户该月的使用指标；未检索到时返回空字符串

    注意：返回类型注解写的是 str，但命中数据时实际返回的是 dict
    （{'特征': ..., '效率': ..., ...}）；框架在封装 ToolMessage 时会把它转成
    字符串交给模型，运行不受影响，但注解与实现不一致。
    """
    # 首次调用时触发惰性加载，之后直接命中内存缓存
    generate_external_data()

    try:
        return external_data[user_id][month]
    except KeyError:
        # user_id 不存在或该用户该月无记录都会走到这里，统一按「未检索到」处理
        logger.warning(
            f"[fetch_external_data]未能检索到用户：{user_id}在{month}的使用记录数据"
        )
        return ""
    

@tool(
    description="无入参，无返回值，调用后触发中间件自动为报告生成的场景动态注入上下文信息，为后续提示词切换提供上下文信息"
)
def fill_context_for_report():
    """报告场景的「信号」工具：函数体本身没有业务逻辑。

    模型从用户意图中判断出「要生成使用报告」时会调用本工具；
    middleware 中的 monitor_tool 捕获到这次调用后，会把 runtime.context["report"]
    置为 True，随后 report_prompt_switch 将系统提示词切换为报告生成提示词。
    也就是说：工具名和 description 是写给模型看的「开关按钮」，真正的开关在中间件里。

    :return: 固定字符串，仅作为工具调用成功的回执
    """
    return "fill_context_for_report已调用"
