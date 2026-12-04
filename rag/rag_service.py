
"""
总结服务类：用户提问，搜索参考资料，将提问和参考资料提交给模型，让模型总结回复

模块职责：RAG 流程的「检索 + 总结」环节——先用 Retriever 从向量库召回相关片段，
再把问题与片段一起交给大模型生成最终回答，供 agent 层的 rag_summarize 工具调用。
导入副作用：导入 model.factory 时会创建全局 chat_model，并校验 .env 中的
OPENAI_API_KEY / OPENAI_BASE_URL（缺失会直接 raise）。
"""
from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from rag.vector_store import VectorStoreService
from utils.prompt_loader import load_rag_prompts
from langchain_core.prompts import PromptTemplate
from model.factory import chat_model


def print_prompt(prompt):
    """
    LCEL 链中的调试节点：打印渲染后的完整提示词，然后原样透传给下游模型。
    链里放一个普通函数时，LangChain 会自动包装成 RunnableLambda；返回原值即不改变链路数据。
    :param prompt: 上游 PromptTemplate 渲染出的 PromptValue 对象
    :return: 原样返回 prompt
    """
    print("="*20)
    print(prompt.to_string())
    print("="*20)
    return prompt


class RagSummarizeService(object):
    """
    RAG 总结服务：持有向量库检索器、提示词模板与大模型，组装出「检索 -> 拼上下文 -> 总结」的调用链。
    """
    def __init__(self):
        """初始化：连接向量库、取得检索器、加载 RAG 提示词并组装总结链。"""
        # 连接已持久化的 Chroma 向量库（此处不触发入库，入库由 load_document 负责）
        self.vector_store = VectorStoreService()
        # as_retriever 把向量库包装成标准 Retriever 接口，invoke(query) 即相似度检索
        self.retriever = self.vector_store.get_retriever()
        # 从 prompts/ 下的 txt 加载 RAG 提示词，其中的 {input}、{context} 占位符留到调用时填充
        self.prompt_text = load_rag_prompts()
        self.prompt_template = PromptTemplate.from_template(self.prompt_text)
        self.model = chat_model
        self.chain = self._init_chain()

    def _init_chain(self):
        """
        用 LCEL 管道符组装执行链：提示词模板 -> 打印调试 -> 大模型 -> 字符串解析。
        「|」是 LangChain Expression Language 的组合符，把多个 Runnable 串成一条链，
        chain.invoke(...) 时数据依次流经各节点；StrOutputParser 把模型输出取成纯文本。
        :return: 组装好的 RunnableSequence 链
        """
        chain = self.prompt_template | print_prompt | self.model | StrOutputParser()
        return chain

    def retriever_docs(self, query: str) -> list[Document]:
        """
        从向量库检索与问题最相关的 k 条文档片段（k 在 config/chroma.yml 中配置）。
        :param query: 用户问题原文
        :return: Document 列表，每项含 page_content（片段文本）与 metadata（来源等元数据）
        """
        return self.retriever.invoke(query)

    def rag_summarize(self, query: str) -> str:
        """
        执行一次完整 RAG 问答：先检索参考资料，拼成上下文字符串，再交给大模型总结回答。
        :param query: 用户问题原文
        :return: 大模型生成的最终回答文本
        """

        context_docs = self.retriever_docs(query)

        # 把多条检索结果按「【参考资料n】...」编号拼成一个大字符串，对应模板中的 {context}；
        # 连 metadata 一起给模型，便于回答时引用来源
        context = ""
        counter = 0
        for doc in context_docs:
            counter += 1
            context += f"【参考资料{counter}】: 参考资料：{doc.page_content} | 参考元数据：{doc.metadata}\n"

        return self.chain.invoke(
            {
                "input": query,
                "context": context,
            }
        )


if __name__ == '__main__':
    # 独立自测入口：python -m rag.rag_service 直接验证整条 RAG 链
    rag = RagSummarizeService()

    print(rag.rag_summarize("小户型适合哪些扫地机器人"))
