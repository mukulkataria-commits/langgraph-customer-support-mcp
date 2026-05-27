from pydantic import BaseModel
from typing import Optional, Literal

class ChatRequest(BaseModel):
    message: str
    framework: Optional[Literal["langgraph", "crewai"]] = "langgraph"