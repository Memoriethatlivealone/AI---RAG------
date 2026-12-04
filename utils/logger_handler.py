"""
日志模块：为整个项目提供统一的 logging 配置与 Logger 工厂

模块职责：
- 定义统一的日志格式 DEFAULT_LOG_FORMAT（控制台与文件两个通道共用）
- get_logger() 创建"控制台 + 文件"双输出的 Logger，两个通道可分别设置日志级别
- 模块底部提供全局共享实例 logger，业务代码 from utils.logger_handler import logger 即可直接使用

导入副作用（import 本模块时立即执行）：
1. 计算日志根目录 <项目根>/logs，并用 os.makedirs 创建（已存在则跳过）
2. 创建全局 logger 实例；其中 FileHandler 构造时就会打开（不存在则新建）当天的日志文件
"""
import logging
from utils.path_tool import get_abs_path
import os
from datetime import datetime

# 日志保存的根目录
LOG_ROOT = get_abs_path("logs")

# 确保日志的目录存在
# exist_ok=True：目录已存在时不抛异常，重复 import / 多次执行都安全
os.makedirs(LOG_ROOT, exist_ok=True)

# 日志的格式配置  error info debug
# 字段含义：时间 - Logger名 - 级别 - 源文件名:行号 - 消息体；两个 Handler 共用，保证两处日志样式一致
DEFAULT_LOG_FORMAT = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(filename)s:%(lineno)d - %(message)s'
)


def get_logger(
        name: str = "agent",
        console_level: int = logging.INFO,
        file_level: int = logging.DEBUG,
        log_file = None,
) -> logging.Logger:
    """
    获取一个"控制台 + 文件"双通道输出的 Logger

    日志级别采用两级过滤：一条日志先过 Logger 自身级别，再过各 Handler 的级别，两处都放行才会输出。
    这里把 Logger 本体设为最低的 DEBUG，相当于本体不拦截，由各 Handler 自己决定放行什么：
    控制台只显示 INFO 及以上（保持界面干净），文件记录 DEBUG 及以上（保留全量现场）。

    :param name: Logger 名称；logging 内部按名字全局缓存，同名返回同一个 Logger 对象
    :param console_level: 控制台 Handler 的级别，默认 INFO
    :param file_level: 文件 Handler 的级别，默认 DEBUG
    :param log_file: 日志文件完整路径；不传则自动使用 logs/<name>_<当天日期>.log
    :return: 配置完成的 logging.Logger
    """
    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)

    # 避免重复添加Handler
    # 同名 Logger 是全局唯一的，若不加判断，每调用一次本函数就会多挂一套 Handler，导致一条日志重复写多遍
    # 注意：这也意味着同名再次调用时，新的级别/路径参数会被静默忽略，直接返回首次创建的实例
    if logger.handlers:
        return logger

    # 控制台Handler
    # StreamHandler 默认输出到 stderr；它的级别与文件 Handler 各自独立设置，互不影响
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_level)
    console_handler.setFormatter(DEFAULT_LOG_FORMAT)

    logger.addHandler(console_handler)

    # 文件Handler
    if not log_file:        # 日志文件的存放路径
        # 文件名按"Logger名_当天日期"生成，天然按天区分日志
        # 注意：文件名在创建时就已固定，进程跨天运行不会自动切到新日期的文件（未使用 RotatingFileHandler）
        log_file = os.path.join(LOG_ROOT, f"{name}_{datetime.now().strftime('%Y%m%d')}.log")

    # encoding='utf-8'：避免中文日志在 Windows 默认 GBK 编码下写入文件时乱码
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(file_level)
    file_handler.setFormatter(DEFAULT_LOG_FORMAT)

    logger.addHandler(file_handler)

    return logger


# 快捷获取日志器
# 模块级共享实例：import 本模块即完成初始化，项目各处直接复用同一个 logger，避免层层传参
logger = get_logger()


if __name__ == '__main__':
    # 手动自测：输出四种级别的日志，验证控制台/文件双通道与级别过滤（DEBUG 只进文件、不进控制台）
    logger.info("信息日志")
    logger.error("错误日志")
    logger.warning("警告日志")
    logger.debug("调试日志")
