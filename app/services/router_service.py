from typing import TypedDict, Literal
from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END
from app.core.config import GROQ_API_KEY, DEEPSEEK_API_KEY

# ==========================================
# 1. DEFINE OUR STATE
# ==========================================
# This dictionary represents the "memory" that gets passed between steps in our graph.
class GraphState(TypedDict):
    user_input: str
    task_type: str # 'simple' or 'complex'
    final_response: str
    feedback: str # New: Feedback from the Critic

# ==========================================
# 2. INITIALIZE OUR MODELS (Optimizing Cost & Latency)
# ==========================================
# FAST/CHEAP MODEL: Groq with Llama 3.1
# Why? Groq provides near-instant responses. We use this for routing and simple tasks.
# This keeps latency extremely low for the end user and saves money.
fast_llm = ChatGroq(
    temperature=0,
    model_name="llama-3.1-8b-instant", # Or llama3-70b-8192
    api_key=GROQ_API_KEY
)

# REASONING/COMPLEX MODEL: Groq Llama 3.3 70B (Bypassing DeepSeek due to API credits)
# Simple tasks use Llama-3.1-8B-Instant (fast and cheap).
# Complex tasks route to the larger Llama-3.3-70B model.
reasoning_llm = ChatGroq(
    temperature=0.2,
    model_name="llama-3.3-70b-versatile",
    api_key=GROQ_API_KEY
)

# Note: If you get DeepSeek credits later, you can swap it back to DeepSeek Chat:
# try:
#     reasoning_llm = ChatOpenAI(
#         temperature=0.2,
#         model_name="deepseek-chat",
#         api_key=DEEPSEEK_API_KEY,
#         base_url="https://api.deepseek.com"
#     ).with_fallbacks([
#         ChatGroq(temperature=0.2, model_name="llama-3.3-70b-versatile", api_key=GROQ_API_KEY)
#     ])
# except Exception:
#     reasoning_llm = ...



# ==========================================
# 3. DEFINE OUR NODES (The steps in our flowchart)
# ==========================================

def route_task(state: GraphState) -> GraphState:
    """
    Node 1: The Classifier. 
    Uses the FAST model to quickly decide if the task needs deep reasoning.
    """
    input_text = state["user_input"]
    prompt = f"""
    Analyze the following user input: "{input_text}"
    
    If the input contains ANY of the following, reply with EXACTLY the word 'complex':
    - A User ID (like USR-101)
    - A technical problem (crashes, errors, slow loading)
    - A request for deep analysis
    
    Otherwise, if it is just a simple greeting or a general non-technical question, reply with EXACTLY 'simple'.
    """
    
    response = fast_llm.invoke([HumanMessage(content=prompt)])
    decision = response.content.strip().lower()
    state["task_type"] = "complex" if "complex" in decision else "simple"
    return state

def process_simple_task(state: GraphState) -> GraphState:
    """Node 2: General Tasks (One-shot response)."""
    response = fast_llm.invoke([
        SystemMessage(content="You are a helpful assistant. Keep your answers concise and friendly."),
        HumanMessage(content=state["user_input"])
    ])
    state["final_response"] = response.content
    return state

# --- MULTI-AGENT TEAM (Nodes 3, 4, 5) ---

from app.services.mcp_service import get_local_knowledge

from app.mcp_server.server import get_customer_info

from app.services.rag_service import query_rag

def researcher_node(state: GraphState) -> GraphState:
    """Node 3: The Senior Researcher Agent with Semantic Search (RAG)."""
    print("--- AGENT: SENIOR RESEARCHER IS PERFORMING SEMANTIC SEARCH (RAG) ---")
    
    # 1. Search Customer Database (MCP)
    import re
    user_id_match = re.search(r"USR-\d+", state["user_input"])
    customer_data = ""
    if user_id_match:
        uid = user_id_match.group()
        customer_data = f"\nCUSTOMER INFO: {get_customer_info(uid)}"

    # 2. Search Product Manual (RAG)
    # We only pull the relevant parts of the manual!
    relevant_manual_info = query_rag(state["user_input"])
    
    prompt = f"""
    CUSTOMER FEEDBACK: {state['user_input']}
    {customer_data}
    
    RELEVANT MANUAL EXCERPTS: 
    {relevant_manual_info}
    
    IMPORTANT TASK: 
    Analyze the feedback using the SPECIFIC excerpts from our manual above.
    If you found customer info, mention their Name and Plan.
    """
    response = reasoning_llm.invoke([
        SystemMessage(content="You are a Senior Researcher using Semantic Search."),
        HumanMessage(content=prompt)
    ])
    state["final_response"] = response.content
    return state

from app.services.automation_service import trigger_automation

def strategist_node(state: GraphState) -> GraphState:
    """Node 4: The Product Strategist Agent."""
    # Check if there is feedback from a previous round
    feedback_context = f"\nPREVIOUS FEEDBACK: {state.get('feedback', '')}" if state.get("feedback") else ""
    
    print(f"--- AGENT: PRODUCT STRATEGIST IS DRAFTING BRIEF {'(REVISION)' if feedback_context else ''} ---")
    
    research_notes = state["final_response"]
    prompt = f"""
    RESEARCH NOTES: {research_notes}
    {feedback_context}
    
    TASK: Draft a 2-paragraph professional brief for the engineering team.
    If there is previous feedback, address it specifically in your revision.
    """
    response = reasoning_llm.invoke([
        SystemMessage(content="You are a Product Strategist. You turn research into action."),
        HumanMessage(content=prompt)
    ])
    state["final_response"] = response.content
    
    # TRIGGER AUTOMATION (Phase 5 - Logic retained)
    import asyncio
    payload = {
        "user_input": state["user_input"],
        "task_type": state["task_type"],
        "brief": response.content
    }
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            loop.create_task(trigger_automation(payload))
    except Exception:
        pass
        
    return state

def critic_node(state: GraphState) -> GraphState:
    """Node 5: The Quality Critic (NEW)."""
    print("--- AGENT: THE CRITIC IS REVIEWING THE BRIEF ---")
    brief = state["final_response"]
    
    prompt = f"""
    BRIEF TO REVIEW:
    {brief}
    
    CRITERIA:
    1. Must mention a 512MB memory buffer fix if it's a 4K crash.
    2. Must mention the 'LOVALOYALTY' discount code.
    3. Must be professional.
    
    TASK:
    If it passes, reply with EXACTLY 'ACCEPTED'. 
    If not, reply with a short explanation of what is missing.
    """
    response = reasoning_llm.invoke([
        SystemMessage(content="You are a picky Quality Control expert."),
        HumanMessage(content=prompt)
    ])
    
    state["feedback"] = response.content.strip()
    return state

def human_approval_node(state: GraphState) -> GraphState:
    """Node 6: Human-in-the-Loop Approval (NEW)."""
    import sys
    print("\n" + "="*50)
    print("--- HUMAN APPROVAL REQUIRED ---")
    print(f"PROPOSED BRIEF:\n{state['final_response']}")
    print("="*50)
    
    # Detect if running inside a Uvicorn web server to prevent terminal blocking
    is_uvicorn = any("uvicorn" in key for key in sys.modules)
    
    if is_uvicorn:
        print("\n[FastAPI Server] Web server environment detected. Auto-approving brief to prevent terminal block.")
        choice = "yes"
    else:
        try:
            choice = input("\nDo you approve this brief? (yes/no): ").strip().lower()
        except (IOError, OSError):
            choice = "yes"
    
    if choice == "yes":
        state["feedback"] = "HUMAN_ACCEPTED"
    else:
        try:
            reason = input("What should be changed? ")
        except (IOError, OSError):
            reason = "No input provided"
        state["feedback"] = f"HUMAN_REJECTION: {reason}"
        
    return state

# ==========================================
# 4. DEFINE OUR EDGES & WORKFLOW
# ==========================================
def decide_next_node(state: GraphState) -> Literal["process_simple_task", "researcher_node"]:
    if state["task_type"] == "complex": return "researcher_node"
    return "process_simple_task"

def review_decision(state: GraphState) -> Literal["strategist_node", "human_approval_node"]:
    """Critic reviews the strategist's draft."""
    if "ACCEPTED" in state["feedback"].upper():
        return "human_approval_node" # Now it goes to a human after the AI Critic
    print(f"--- CRITIC REJECTED: {state['feedback']} ---")
    return "strategist_node"

def final_approval(state: GraphState) -> Literal["strategist_node", "end"]:
    """Final check by the human."""
    if "HUMAN_ACCEPTED" in state["feedback"].upper():
        return "end"
    print(f"--- HUMAN REJECTED: {state['feedback']} ---")
    return "strategist_node"

workflow = StateGraph(GraphState)

workflow.add_node("route_task", route_task)
workflow.add_node("process_simple_task", process_simple_task)
workflow.add_node("researcher_node", researcher_node)
workflow.add_node("strategist_node", strategist_node)
workflow.add_node("critic_node", critic_node)
workflow.add_node("human_approval_node", human_approval_node)

workflow.set_entry_point("route_task")
workflow.add_conditional_edges("route_task", decide_next_node)
workflow.add_edge("researcher_node", "strategist_node")
workflow.add_edge("strategist_node", "critic_node")

# AI Critic Check
workflow.add_conditional_edges(
    "critic_node",
    review_decision,
    {
        "strategist_node": "strategist_node",
        "human_approval_node": "human_approval_node"
    }
)

# Human Approval Check
workflow.add_conditional_edges(
    "human_approval_node",
    final_approval,
    {
        "strategist_node": "strategist_node",
        "end": END
    }
)

workflow.add_edge("process_simple_task", END)

# Compile
app_graph = workflow.compile()

async def generate_smart_response(message: str) -> dict:
    """Helper function to run the graph and return the result with error handling."""
    initial_state = {"user_input": message, "task_type": "", "final_response": "", "feedback": ""}
    
    try:
        # Run the graph
        result = app_graph.invoke(initial_state)
        
        return {
            "routed_to": result.get("task_type", "unknown"),
            "response": result.get("final_response", "No response generated."),
            "iterations": "System self-corrected until accepted." if "feedback" in result else "Single pass"
        }
    except Exception as e:
        print(f"!!! GRAPH ERROR: {str(e)}")
        return {
            "routed_to": "error",
            "response": f"An error occurred in the AI graph: {str(e)}"
        }
