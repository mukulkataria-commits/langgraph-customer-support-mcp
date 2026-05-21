from fastapi import APIRouter
from app.schemas.chat_schema import ChatRequest
from app.services.router_service import generate_smart_response

router = APIRouter()

@router.post("/chat")
async def chat(request: ChatRequest):
    # Use our new LangGraph workflow!
    result = await generate_smart_response(request.message)

    return {
        "input": request.message,
        "routed_to": result["routed_to"],
        "response": result["response"]
    }