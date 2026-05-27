import re
from langchain_groq import ChatGroq
from app.core.config import GROQ_API_KEY
from app.mcp_server.server import get_customer_info
from app.services.rag_service import query_rag

# Initialize the Groq Large Model for our agents
llm = ChatGroq(
    temperature=0.2,
    model_name="llama-3.3-70b-versatile",
    api_key=GROQ_API_KEY
)

def run_crew_support_flow(user_input: str) -> dict:
    """
    Executes a CrewAI multi-agent workflow to analyze the query and produce a support response.
    Includes an automatic fallback to a direct LLM call if the CrewAI kickoff fails or crewai is not installed.
    """
    # 1. Gather context beforehand (to pass as rich task inputs)
    # A. Search Customer Database (MCP)
    user_id_match = re.search(r"USR-\d+", user_input)
    customer_data = "No customer database match."
    if user_id_match:
        uid = user_id_match.group()
        customer_data = get_customer_info(uid)

    # B. Search Product Manual (RAG)
    relevant_manual_info = query_rag(user_input)

    try:
        # Dynamic import to make the application startup fail-safe if crewai is not installed
        from crewai import Agent, Task, Crew

        # 2. Define CrewAI Agents
        researcher = Agent(
            role="Product Support Researcher",
            goal="Extract key facts, troubleshooting steps, and customer tier from context.",
            backstory="You are a meticulous researcher. You isolate the technical specifications and guidelines relevant to the query.",
            verbose=True,
            allow_delegation=False,
            llm=llm
        )

        analyst = Agent(
            role="Customer Support Analyst",
            goal="Draft a friendly, professional email response addressing the customer's issues.",
            backstory="You are an empathetic, clear support writer. You follow business instructions and policy strictly while keeping users happy.",
            verbose=True,
            allow_delegation=False,
            llm=llm
        )

        # 3. Define Tasks
        research_task = Task(
            description=f"""
            Analyze the customer query and associated systems context:
            - Customer Query: {user_input}
            - Customer DB Profile: {customer_data}
            - Relevant Product Manual Info: {relevant_manual_info}
            
            Isolate user constraints, resolution recommendations, and any specific policies (e.g., discounts).
            """,
            expected_output="A structured summary of user details, technical resolution steps, and policy rules.",
            agent=researcher
        )

        draft_task = Task(
            description=f"""
            Write a professional customer support email draft.
            Ensure you address the user's issue and mention policy details if applicable (e.g. if the user is Premium and has a crash, offer discount code 'LOVALOYALTY').
            Keep the email draft concise, friendly, and professional (2 paragraphs maximum).
            """,
            expected_output="A polished support email draft directly addressing the customer.",
            agent=analyst
        )

        # 4. Assemble and Run the Crew
        crew = Crew(
            agents=[researcher, analyst],
            tasks=[research_task, draft_task],
            verbose=True
        )
        # Run synchronous kickoff
        result = crew.kickoff()
        final_brief = str(result)
        
        return {
            "routed_to": "crewai (complex)",  # Mark route as CrewAI
            "response": final_brief
        }
    except Exception as e:
        print(f"!!! CrewAI execution error, falling back to direct LLM routing: {str(e)}")
        # Fallback to direct Groq LLM call using gathered context to keep the service robust
        fallback_prompt = f"""
        You are a Senior Customer Support Analyst. Review the context and query, then draft a professional response.
        
        CONTEXT:
        {customer_data}
        {relevant_manual_info}
        
        QUERY: {user_input}
        
        Write a friendly and professional response email draft (maximum 2 paragraphs).
        """
        response = llm.invoke(fallback_prompt)
        return {
            "routed_to": "crewai (fallback)",
            "response": response.content
        }

