"""
向量库服务模块：负责知识库文件的切分入库与相似度检索。

核心流程：扫描 data/ 目录下的 txt/pdf -> 计算文件 MD5 去重 -> 按字符切成 Chunk
-> 用本地 bge Embedding 模型转向量 -> 写入 Chroma 持久化目录。
导入副作用：导入 model.factory 会实例化本地 Embedding 模型（加载本地模型文件）；
实例化本类时会打开（不存在则创建）配置中的 chroma_db 持久化目录。
"""
from langchain_chroma import Chroma
from langchain_core.documents import Document
from utils.config_handler import chroma_conf
from model.factory import embed_model
from langchain_text_splitters import RecursiveCharacterTextSplitter
from utils.path_tool import get_abs_path
from utils.file_handler import pdf_loader, txt_loader, listdir_with_allowed_type, get_file_md5_hex
from utils.logger_handler import logger
import os


class VectorStoreService:
    """
    向量库服务：封装 Chroma 的连接、文本切分器，以及知识库文件的增量入库与检索。
    检索侧由 RagSummarizeService 调用 get_retriever，入库侧由 load_document 完成。
    """
    def __init__(self):
        """初始化：连接（不存在则创建）本地持久化的 Chroma 集合，并创建递归字符文本切分器。"""
        # 连接（不存在则创建）本地持久化的 Chroma 向量库；
        # collection_name 相当于数据库里的"表"，同一目录下按集合隔离数据
        self.vector_store = Chroma(
            collection_name=chroma_conf["collection_name"],
            # Embedding 函数：入库时把文本转向量、检索时把 query 转向量，两侧必须用同一模型
            embedding_function=embed_model,
            persist_directory=get_abs_path(chroma_conf["persist_directory"]),
        )

        # 递归字符切分器：按 separators 优先级（先段落、再换行、再句末符号）逐层尝试切分；
        # length_function=len 表示 chunk_size / chunk_overlap 按字符数计，而不是 token 数
        self.spliter = RecursiveCharacterTextSplitter(
            chunk_size=chroma_conf["chunk_size"],
            chunk_overlap=chroma_conf["chunk_overlap"],
            separators=chroma_conf["separators"],
            length_function=len,
        )

    def get_retriever(self):
        """
        把向量库包装成 LangChain 标准 Retriever 接口，便于接入 LCEL 链或 Agent 工具。
        :return: 相似度检索器，每次查询返回最相似的 k 条 Document（k 来自 chroma.yml 配置）
        """
        return self.vector_store.as_retriever(search_kwargs={"k": chroma_conf["k"]})

    def load_document(self):
        """
        从数据文件夹内读取数据文件，转为向量存入向量库
        要计算文件的MD5做去重
        增量入库：以文件内容的 MD5 为指纹，已处理过的文件跳过；失败的文件不记 MD5，下次运行会重试
        :return: None
        """

        def check_md5_hex(md5_for_check: str):
            """
            检查文件 MD5 是否已在记录文件中（即该文件是否已经入过库）。
            记录文件不存在时会先创建一个空文件。
            :param md5_for_check: 待检查文件的 MD5 十六进制字符串
            :return: True 表示已入库过，False 表示未入库
            """
            if not os.path.exists(get_abs_path(chroma_conf["md5_hex_store"])):
                # 创建文件
                open(get_abs_path(chroma_conf["md5_hex_store"]), "w", encoding="utf-8").close()
                return False            # md5 没处理过

            with open(get_abs_path(chroma_conf["md5_hex_store"]), "r", encoding="utf-8") as f:
                for line in f.readlines():
                    line = line.strip()
                    if line == md5_for_check:
                        return True     # md5 处理过

                return False            # md5 没处理过

        def save_md5_hex(md5_for_check: str):
            """
            把已成功入库的文件 MD5 追加写入记录文件（一行一个 MD5）。
            :param md5_for_check: 已入库文件的 MD5 十六进制字符串
            """
            with open(get_abs_path(chroma_conf["md5_hex_store"]), "a", encoding="utf-8") as f:
                f.write(md5_for_check + "\n")

        def get_file_documents(read_path: str):
            """
            按文件后缀选择对应的 Loader，把文件读成 LangChain Document 列表。
            txt 整文件读成一个 Document；PDF 按页生成多个 Document。
            :param read_path: 待读取文件的绝对路径
            :return: Document 列表；后缀不匹配时返回空列表
            """
            if read_path.endswith("txt"):
                return txt_loader(read_path)

            if read_path.endswith("pdf"):
                return pdf_loader(read_path)

            return []

        # 扫描知识库目录第一层（不递归子目录），只保留配置允许的后缀（txt/pdf）
        # 注意：listdir_with_allowed_type 在目录不存在时错误地返回后缀元组而非空列表，
        # 届时 ('txt', 'pdf') 会被当成文件路径进入下面的循环——data/ 目录存在时不会触发
        allowed_files_path: list[str] = listdir_with_allowed_type(
            get_abs_path(chroma_conf["data_path"]),
            tuple(chroma_conf["allow_knowledge_file_type"]),
        )

        for path in allowed_files_path:
            # 获取文件的MD5
            md5_hex = get_file_md5_hex(path)

            # MD5 命中记录说明该文件已入库，直接跳过；文件内容变化后 MD5 改变，会作为新文件重新入库
            if check_md5_hex(md5_hex):
                logger.info(f"[加载知识库]{path}内容已经存在知识库内，跳过")
                continue

            try:
                documents: list[Document] = get_file_documents(path)

                # 空文件或解析不出文本时不记 MD5，下次运行仍会尝试处理
                if not documents:
                    logger.warning(f"[加载知识库]{path}内没有有效文本内容，跳过")
                    continue

                # 把整篇文档切成多个 Chunk；切分器会自动让每片继承原文档的 metadata（如来源路径）
                split_document: list[Document] = self.spliter.split_documents(documents)

                if not split_document:
                    logger.warning(f"[加载知识库]{path}分片后没有有效文本内容，跳过")
                    continue

                # 将内容存入向量库
                # add_documents 内部先对每片文本调用 Embedding 模型转向量，再连同 metadata 写入持久化目录
                self.vector_store.add_documents(split_document)

                # 记录这个已经处理好的文件的md5，避免下次重复加载
                # 注意顺序：先入库成功才记 MD5，中途失败的文件不会被标记，下次运行自动重试
                save_md5_hex(md5_hex)

                logger.info(f"[加载知识库]{path} 内容加载成功")
            except Exception as e:
                # exc_info为True会记录详细的报错堆栈，如果为False仅记录报错信息本身
                logger.error(f"[加载知识库]{path}加载失败：{str(e)}", exc_info=True)
                continue


if __name__ == '__main__':
    # 独立入口：执行一次知识库入库，再用关键词"迷路"自测检索效果
    vs = VectorStoreService()

    vs.load_document()

    retriever = vs.get_retriever()

    res = retriever.invoke("迷路")
    for r in res:
        print(r.page_content)
        print("-"*20)


