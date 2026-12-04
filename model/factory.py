"""模型工厂模块：统一创建并导出项目中使用的两类模型实例。

在项目中的位置：
- ChatModelFactory 产出的 chat_model（ChatOpenAI）供 agent/ 的 ReAct 智能体做推理与工具调用，
  以及 rag/ 的总结链路使用；
- EmbeddingsFactory 产出的 embed_model（HuggingFaceEmbeddings）供 rag/vector_store.py 的
  Chroma 向量库做文本向量化与检索。

导入时的副作用（注意：import 本模块就会执行）：
1. 通过 utils.config_handler 加载 config/rag.yml 等配置；
2. 校验环境变量 OPENAI_API_KEY / OPENAI_BASE_URL，缺失时直接 raise，使应用启动即失败（fail-fast）；
3. 实例化 chat_model 与 embed_model——其中嵌入模型以 local_files_only 方式加载本地缓存模型，
   若本地无缓存会在 import 阶段抛错。
"""
import os
from abc import ABC, abstractmethod
from typing import Optional

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_openai import ChatOpenAI
from utils.config_handler import rag_conf

# API Key 与 Base URL 从 .env 读取（由 utils/config_handler.py 加载），不写死在代码或 yaml 中
API_KEY = os.getenv("OPENAI_API_KEY")
BASE_URL = os.getenv("OPENAI_BASE_URL")

# 在 import 阶段就做校验（fail-fast）：宁可启动时报错，也不要等首次调用 LLM 时才失败
if not API_KEY:
    raise RuntimeError("未配置 OPENAI_API_KEY，请在项目根目录的 .env 文件中填写")

if not BASE_URL:
    raise RuntimeError("未配置 OPENAI_BASE_URL，请在项目根目录的 .env 文件中填写")


class BaseModelFactory(ABC):
    """模型工厂的抽象基类（抽象工厂模式）。

    约束所有模型工厂都实现统一的 generator() 接口，使上层调用方
    不依赖具体模型类（ChatOpenAI / HuggingFaceEmbeddings），便于替换实现。
    """

    @abstractmethod
    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        """创建并返回一个模型实例。

        :return: 嵌入模型（Embeddings）或对话模型（BaseChatModel）实例，由子类决定具体类型
        """
        pass


class ChatModelFactory(BaseModelFactory):
    """对话模型工厂：创建基于 OpenAI 兼容协议的 ChatOpenAI 实例。

    通过 base_url 指向 OpenAI 兼容的网关（如 DeepSeek、通义等），
    因此 model / api_key / base_url 三者必须与所用服务商匹配。
    """

    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        """创建对话模型实例。

        :return: 配置好的 ChatOpenAI 实例，模型名取自 rag.yml 的 chat_model_name
        """
        return ChatOpenAI(
            model=rag_conf["chat_model_name"],
            api_key=API_KEY,
            base_url=BASE_URL,
        )


class EmbeddingsFactory(BaseModelFactory):
    """嵌入模型工厂：创建本地 HuggingFace 嵌入模型实例。

    供 Chroma 向量库使用：入库时把文本块转成向量，检索时把查询转成向量做相似度匹配。
    """

    def generator(self) -> Optional[Embeddings | BaseChatModel]:
        """创建嵌入模型实例。

        :return: 配置好的 HuggingFaceEmbeddings 实例，模型名取自 rag.yml 的 embedding_model_name
        """
        # 使用本地下载的中文向量模型 BAAI/bge-small-zh-v1.5（约 91MB，输出 512 维）
        return HuggingFaceEmbeddings(
            model_name=rag_conf["embedding_model_name"],
            model_kwargs={"local_files_only": True},  # 只读本地缓存，不联网下载
            encode_kwargs={"normalize_embeddings": True},  # 归一化后可用余弦/L2 检索
        )


# 模块级单例：import 本模块即完成创建，全局各处共用同一份模型实例，
# 避免重复加载（嵌入模型加载到内存/显存的代价较高）
chat_model = ChatModelFactory().generator()
embed_model = EmbeddingsFactory().generator()
