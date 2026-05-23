import json
import os


class Settings:
    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if Settings._initialized:
            return
        Settings._initialized = True

        # 项目基础
        self.PROJECT_NAME: str = os.getenv("PROJECT_NAME", "BI-Agent")
        self.VERSION: str = os.getenv("VERSION", "1.0.0")

        # MySQL（系统数据库）
        self.MYSQL_HOST: str = os.getenv("MYSQL_HOST", "localhost")
        self.MYSQL_PORT: int = int(os.getenv("MYSQL_PORT", "3306"))
        self.MYSQL_USER: str = os.getenv("MYSQL_USER", "root")
        self.MYSQL_PASSWORD: str = os.getenv("MYSQL_PASSWORD", "liyu203110922")
        self.MYSQL_DB: str = os.getenv("MYSQL_DB", "bi_agent")

        # Redis
        self.REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")
        self.REDIS_PORT: int = int(os.getenv("REDIS_PORT", "6379"))
        self.REDIS_PASSWORD: str = os.getenv("REDIS_PASSWORD", "123456")
        self.REDIS_DB: int = int(os.getenv("REDIS_DB", "0"))

        # Redis缓存配置
        self.REDIS_KEY_PREFIX: str = os.getenv("REDIS_KEY_PREFIX", "session")
        self.REDIS_CONTEXT_TTL_SECONDS: int = int(os.getenv("REDIS_CONTEXT_TTL_SECONDS", "7200"))
        self.REDIS_CHECKPOINT_TTL_SECONDS: int = int(os.getenv("REDIS_CHECKPOINT_TTL_SECONDS", "7200"))
        self.REDIS_MAX_CONTEXT_ROUNDS: int = int(os.getenv("REDIS_MAX_CONTEXT_ROUNDS", "10"))

        # Milvus
        self.MILVUS_HOST: str = os.getenv("MILVUS_HOST", "117.72.112.16")
        self.MILVUS_PORT: int = int(os.getenv("MILVUS_PORT", "19530"))
        self.MILVUS_DB_NAME: str = os.getenv("MILVUS_DB_NAME", "bi_agent_db")
        self.MILVUS_COLLECTION_NAME_KNOWLEDGE: str = os.getenv("MILVUS_COLLECTION_NAME_KNOWLEDGE",
                                                               "knowledge_embeddings")
        self.MILVUS_COLLECTION_NAME_TABLE: str = os.getenv("MILVUS_COLLECTION_NAME_TABLE", "table_embeddings")

        # LLM
        # self.LLM_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "")
        self.LLM_MODEL_NAME: str = os.getenv("LLM_MODEL_NAME", "qwen3.6-plus")
        self.LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
        self.LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.1"))
        self.LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))
        self.LLM_EMBEDDING_MODEL: str = os.getenv("LLM_EMBEDDING_MODEL", "text-embedding-v4")

        # AES 加密
        self.AES_SECRET_KEY: str = os.getenv("AES_SECRET_KEY", "bi_agent_aes_key_2024_12345678")

        # JWT
        self.JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY",
                                             "033eba2c52ecc07be86b9435f5ac1c5133e0776e7a3982c69aaeb73d998f9673")
        self.JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.JWT_EXPIRES: int = int(os.getenv("JWT_EXPIRES", "24"))  # 单位: 小时

        # 文件上传
        self.ALLOWED_TYPES: list = os.getenv("ALLOWED_TYPES", ["md","txt","pdf"])
        self.UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", "uploads")
        self.MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "10485760"))  # 10MB

        # 文档分块配置
        self.CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", "500"))
        self.CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", "50"))
        self.CHUNK_SEPARATORS: list = json.loads(
            os.getenv("CHUNK_SEPARATORS", '["\\n\\n","\\n","。","！","？",".","!","?"," ",""]')
        )

        # SQL 执行限制
        self.SQL_TIMEOUT_SECONDS: int = int(os.getenv("SQL_TIMEOUT_SECONDS", "30"))
        self.SQL_MAX_ROWS: int = int(os.getenv("SQL_MAX_ROWS", "1000"))
        self.SQL_MAX_DEPTH: int = int(os.getenv("SQL_MAX_DEPTH", "3"))

        # 提示词中选取案例最多数量（小于等于3）
        self.MAX_EXAMPLE_COUNT: int = int(os.getenv("MAX_EXAMPLE_COUNT", "3"))

    @property
    def MYSQL_URL(self) -> str:
        return (
            f"mysql+aiomysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
            f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DB}"
            f"?charset=utf8mb4"
        )

    @property
    def REDIS_URL(self) -> str:
        return f"redis://:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    @property
    def MILVUS_URI(self) -> str:
        return f"http://{self.MILVUS_HOST}:{self.MILVUS_PORT}"


settings = Settings()
