"""
文件工具集：为 RAG 知识库入库流程（rag/vector_store.py）提供底层文件操作——
按内容计算文件 MD5 作为去重"指纹"、按后缀过滤目录中的知识文件、把 PDF/TXT 加载为
LangChain Document 列表。本模块导入时无副作用。
"""
import os
import hashlib
from utils.logger_handler import logger
from langchain_core.documents import Document
from langchain_community.document_loaders import PyPDFLoader, TextLoader


def get_file_md5_hex(filepath: str):     # 获取文件的md5的十六进制字符串
    """
    计算文件内容的 MD5 十六进制摘要，作为知识库去重的"文件指纹"（内容一变指纹就变）。

    :param filepath: 待计算的文件路径
    :return: 32 位小写十六进制字符串；文件不存在、不是文件或读取失败时返回 None（只记日志，不抛异常）
    """
    if not os.path.exists(filepath):
        logger.error(f"[md5计算]文件{filepath}不存在")
        return

    if not os.path.isfile(filepath):
        logger.error(f"[md5计算]路径{filepath}不是文件")
        return

    md5_obj = hashlib.md5()

    chunk_size = 4096       # 4KB分片，避免文件过大爆内存
    try:
        with open(filepath, "rb") as f:     # 必须二进制读取
            # 海象运算符：每次读 4KB 喂给 MD5，读到空 bytes（文件末尾）时循环自然结束
            while chunk := f.read(chunk_size):
                md5_obj.update(chunk)

            """
            chunk = f.read(chunk_size)
            while chunk:
                
                md5_obj.update(chunk)
                chunk = f.read(chunk_size)
            """
            # 注意：上方三引号块是不含海象运算符的等价传统写法，为对照学习而保留，不参与执行
            md5_hex = md5_obj.hexdigest()
            return md5_hex
    except Exception as e:
        logger.error(f"计算文件{filepath}md5失败，{str(e)}")
        return None


def listdir_with_allowed_type(path: str, allowed_types: tuple[str]):        # 返回文件夹内的文件列表（允许的文件后缀）
    """
    列出目录中后缀合法的知识文件，供向量库批量入库。

    :param path: 待扫描的目录
    :param allowed_types: 允许的文件后缀元组，如 ("txt", "pdf")
    :return: 匹配文件的完整路径元组
    """
    files = []

    if not os.path.isdir(path):
        logger.error(f"[listdir_with_allowed_type]{path}不是文件夹")
        # 注意：此处疑似 bug——正常分支返回"文件路径元组"，这里却返回"后缀元组"（如 ('txt','pdf')），
        # 类型不一致；调用方会把后缀名当文件路径继续处理（如拿去算 MD5），报错信息极具误导性。
        # 更合理的写法是返回空元组 ()。本次只加注释不改代码，特此标记。
        return allowed_types

    # os.listdir 只扫第一层、不递归子目录——data/ 下再建子文件夹（如 data/external/）不会入库
    for f in os.listdir(path):
        # str.endswith 传入元组时任一后缀命中即返回 True
        if f.endswith(allowed_types):
            files.append(os.path.join(path, f))

    return tuple(files)


def pdf_loader(filepath: str, passwd=None) -> list[Document]:
    """
    加载 PDF 为 LangChain Document 列表（底层走 pypdf，按页拆分、每页一个 Document，
    metadata 自带 source/page，便于检索结果溯源）。

    :param filepath: PDF 文件路径
    :param passwd: 加密 PDF 的密码，默认 None
    :return: Document 列表
    """
    return PyPDFLoader(filepath, passwd).load()


def txt_loader(filepath: str) -> list[Document]:
    """
    加载 TXT 为 LangChain Document 列表（整个文件作为一个 Document）。

    :param filepath: TXT 文件路径
    :return: Document 列表；固定按 utf-8 解码，GBK 等编码的文件会抛 UnicodeDecodeError
    """
    return TextLoader(filepath, encoding="utf-8").load()
