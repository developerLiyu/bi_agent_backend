import os
import uuid
from datetime import datetime
from aiofiles import open as aio_open
from fastapi import UploadFile
from langchain_community.document_loaders import TextLoader, UnstructuredMarkdownLoader, PyPDFLoader
from langchain_text_splitters import CharacterTextSplitter, RecursiveCharacterTextSplitter

from app.config import settings
from app.utils import path_tool

# 加载配置
ALLOWED_TYPES = settings.ALLOWED_TYPES
UPLOAD_DIR = settings.UPLOAD_DIR
MAX_FILE_SIZE = settings.MAX_FILE_SIZE

CHUNK_SIZE = settings.CHUNK_SIZE
CHUNK_OVERLAP = settings.CHUNK_OVERLAP
CHUNK_SEPARATORS: list = settings.CHUNK_SEPARATORS

def validate_file(filename: str, size: int) -> tuple[bool, str]:
    """异步校验文件"""
    ext = filename.rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_TYPES:
        return False, f"不支持{ext}格式，只支持{'，'.join(ALLOWED_TYPES)}的格式文件"
    if size > MAX_FILE_SIZE:
        return False, "文件超过10MB"
    return True, "合法"

async def async_save_file(file: UploadFile) -> tuple[bool, str]:
    """异步保存文件"""
    ext = file.filename.rsplit(".", 1)[-1].lower()
    filename_temp = f"{uuid.uuid4().hex}.{ext}"
    relative_path_dir = f"{UPLOAD_DIR}/{datetime.now().strftime('%Y%m%d')}"
    abs_path_dir = path_tool.get_abs_path(relative_path_dir)

    # 不存在则创建目录
    os.makedirs(abs_path_dir, exist_ok=True)

    # 创建文件的相对路径和绝对路径
    relative_path_file = os.path.join(relative_path_dir, filename_temp)
    abs_path_file = path_tool.get_abs_path(relative_path_file)

    # 异步写入文件
    async with aio_open(abs_path_file, "wb") as f:
        while chunk := await file.read(1024):
            await f.write(chunk)

    return True, relative_path_file


async def async_read_file_and_split(file_abs_path: str, file_type: str) -> list[str]:
    """
    异步读取文件并按照指定规则进行切分
    :param file_abs_path: 文件绝对路径
    :param file_type: 文件类型
    :return: 切分之后的文本内容块列表
    """
    # 创建加载器
    if file_type == "pdf":
        load = PyPDFLoader(file_path=file_abs_path, mode="page")
    else:
        # markdown、txt、其他类型
        load = TextLoader(file_abs_path, encoding="utf-8")

    # 加载文件内容
    document_list = load.load()

    # 创建分割器
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,  # 分段的最大字符数
        chunk_overlap=CHUNK_OVERLAP,  # 分段之间允许的重叠字符数
        separators=CHUNK_SEPARATORS,  # 分割文档时使用的分隔符
        length_function=len  # 统计字符的依据函数
    )

    # 分割文件内容
    split_docs = splitter.split_documents(document_list)

    # 整理分割之后的文件列表，获取文本内容块列表
    context_chunks = [doc.page_content for doc in split_docs]

    return context_chunks


def delete_file(file_abs_path: str):
    """删除文件"""
    try:
        if os.path.exists(file_abs_path):
            os.remove(file_abs_path)
        return True
    except Exception as e:
        return False