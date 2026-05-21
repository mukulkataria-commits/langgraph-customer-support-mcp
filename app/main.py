from fastapi import FastAPI
from app.routes.chat import router as chat_router

app = FastAPI(
    title="AI Customer Support System",
    version="1.0.0"
)

app.include_router(chat_router)