from dotenv import load_dotenv
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware

from app.routers import auth, data_sources, knowledge_documents, conversations

# 加载环境变量
load_dotenv()

from app.config import settings
from app.utils import exception_handlers

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="数据分析辅助Agent",
    version=settings.VERSION,
    docs_url="/docs"
)

# 应用异常处理器
exception_handlers.register_exception_handler(app)

# 设置允许的来源（可以是域名列表）
origins = [
    "http://localhost:5173"
]
# 添加跨域处理CORS中间件
app.add_middleware(
    CORSMiddleware,  # 使用CORSMiddleware
    allow_origins=origins,  # 允许的来源
    allow_credentials=True,  # 是否允许携带cookie
    allow_methods=["*"],  # 允许的请求方法
    allow_headers=["*"],  # 允许的请求头
)


@app.get("/")
async def root():
    return {"message": "Hello World"}

# 注册路由
app.include_router(auth.router)
app.include_router(data_sources.router)
app.include_router(knowledge_documents.router)
app.include_router(conversations.router)



