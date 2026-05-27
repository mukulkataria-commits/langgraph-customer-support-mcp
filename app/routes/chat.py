import time
from fastapi import APIRouter
from app.schemas.chat_schema import ChatRequest
from app.services.router_service import generate_smart_response
from app.services.crew_service import run_crew_support_flow
from app.services.cache_service import get_cached_response, set_cached_response

router = APIRouter()

@router.post("/chat")
async def chat(request: ChatRequest):
    start_time = time.perf_counter()
    
    # 1. Check cache first using framework-specific key to avoid collision
    cache_key = f"{request.framework}:{request.message}"
    cached_result = get_cached_response(cache_key)
    if cached_result:
        latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
        return {
            "input": request.message,
            "routed_to": cached_result.get("routed_to"),
            "response": cached_result.get("response"),
            "latency_ms": latency_ms,
            "cache_hit": True
        }
    
    # 2. Cache miss: invoke the selected framework workflow
    if request.framework == "crewai":
        result = run_crew_support_flow(request.message)
    else:
        result = await generate_smart_response(request.message)
    
    # 3. Store the successful response in cache for future hits
    if result.get("routed_to") != "error":
        set_cached_response(cache_key, result)
        
    latency_ms = round((time.perf_counter() - start_time) * 1000, 2)
    return {
        "input": request.message,
        "routed_to": result.get("routed_to"),
        "response": result.get("response"),
        "latency_ms": latency_ms,
        "cache_hit": False
    }
