# 🤖 AI Customer Support & Automation System

> [!TIP]
> ### 🎬 Recruiter & Hiring Manager Quick Demo (1-Click)
> * **[Watch the 2-Minute Video Walkthrough](https://loom.com) (Recommended)** — *See the multi-agent orchestration, dynamic routing, RAG manual search, database tools, human approval, and caching latency benchmark in action!*
> * **[Live Swagger API Documentation Page](https://your-app.render.com/docs)** — *Try it out directly inside your browser.*

An enterprise-grade, stateful AI customer support agent and brief-drafting automation pipeline built using **LangGraph**, **FastAPI**, **FastMCP (Model Context Protocol)**, **ChromaDB**, and **Redis**.

The system acts as an intelligent routing and resolution agent. It classifies customer tickets, pulls context from vector product manuals (RAG) and customer databases (MCP), drafts engineering briefs, executes automated tasks, performs AI-critic quality validation with self-correcting routing loops, and incorporates Human-in-the-Loop oversight.

---

## 📊 System Architecture & Data Flow

```mermaid
graph TD
    User([Customer Input]) -->|Sends Ticket| Route[FastAPI Chat Endpoint]
    Route -->|Classifies Intent| Classifier[Intent Classifier Node Llama 3.1]
    
    Classifier -->|Simple Intent| SimpleResponse[Concise Helper Agent]
    SimpleResponse -->|Send Direct Reply| END([End Flow])
    
    Classifier -->|Complex Intent| Researcher[Senior Researcher Agent]
    
    subgraph Context Ingestion & Tool Call
        Researcher -->|Semantic Search| RAG[ChromaDB Vector Store]
        Researcher -->|MCP Client Query| MCP[FastMCP Database Server]
        RAG -->|Product Manual Context| Researcher
        MCP -->|Customer Metadata & Tier| Researcher
    end
    
    Researcher -->|Aggregated Context| Strategist[Product Strategist Agent]
    
    subgraph Automation & Revision
        Strategist -->|Drafts Brief & Triggers| TaskRunner[Async Automation Service]
        Strategist -->|Brief Draft| Critic[Quality Critic Agent]
        
        Critic -->|Fails Criteria| Strategist
    end
    
    Critic -->|Passes Criteria| HITL{Human-in-the-Loop Gate}
    
    HITL -->|Rejected by Analyst| Strategist
    HITL -->|Approved by Analyst| Publish[Final Resolution Brief]
    Publish --> END
```

---

## ✨ Core Engineering Features

### 1. Stateful Multi-Agent Swarm (LangGraph)
The ticket resolution process is designed as a stateful computational graph using **LangGraph**:
*   **Classifier Node:** Uses a fast Groq-hosted Llama 3.1 model to route simple inquiries (greetings/general queries) directly to a lightweight responder, keeping latency minimal.
*   **Researcher Agent:** Extracts key entities (like `User ID`) and runs parallel queries:
    *   **Semantic RAG:** Queries a local Chroma vector database using HuggingFace `all-MiniLM-L6-v2` embeddings to extract specific product manual sections.
    *   **MCP Protocol Database Lookup:** Communicates via Model Context Protocol to query an isolated customer details server.
*   **Product Strategist Agent:** Aggregates research notes to draft technical action briefs for the engineering team.
*   **Quality Critic Agent:** Inspects the generated brief against compliance rules (such as checking for specific system fixes or promotion codes) and triggers self-correction loops on failure.

### 2. Self-Correcting Feedback Loop
Instead of generating a response and passing it straight to the user, the **Quality Critic** acts as an automated QA gate. If a criteria check fails (e.g. failing to mention specific memory buffer configurations or promotional codes), the Critic enqueues feedback into the graph's shared state and reroutes the execution state back to the **Product Strategist** for a prompt-guided revision.

### 3. FastMCP Tool Server
To maintain security and separation of concerns:
*   A standalone **FastMCP Server** (`Customer Database Server`) exposes a `get_customer_info` tool.
*   The agent accesses the client-side database through this standardized JSON-RPC protocol rather than running queries directly on the SQL/JSON data store.

### 4. Human-in-the-Loop (HITL) Checkpoints
For high-impact support briefs, the LangGraph workflow utilizes state persistence to pause execution. A support manager can review the draft, view the AI Critic's evaluation notes, and choose to:
*   **Approve:** Resume execution and publish/close the ticket.
*   **Reject:** Provide textual correction guidance, which routes the execution back to the strategist agent for a customized update.

---

## 🛠️ Technology Stack
*   **Backend framework:** Python 3.12, FastAPI, Uvicorn.
*   **Agentic Orchestration:** LangGraph (StateGraph), LangChain Core.
*   **LLMs & Providers:** ChatGroq (Llama-3.1-8b-instant).
*   **Database & Search:** ChromaDB (Vector Store), local HuggingFaceEmbeddings (`all-MiniLM-L6-v2`), mock JSON-based relational records.
*   **Observability & Telemetry:** Langfuse (LLM monitoring and execution tracing).
*   **DevOps:** Docker, Docker Compose, Redis (State persistence and caching).

---

## 🚀 Running the System Locally

### Prerequisites
*   Docker and Docker Compose installed.
*   A Groq API key (added to `.env`).

### Quick Start
1.  **Clone or navigate to the directory:**
    ```bash
    cd ai_customer_support_system
    ```
2.  **Configure Environment Variables:**
    Create a `.env` file in the root directory:
    ```env
    GROQ_API_KEY=your_groq_api_key_here
    LANGFUSE_PUBLIC_KEY=your_langfuse_public_key_here
    LANGFUSE_SECRET_KEY=your_langfuse_secret_key_here
    LANGFUSE_HOST=https://cloud.langfuse.com
    ```
3.  **Build and Run Microservices:**
    Spin up the Redis backend and FastAPI web server:
    ```bash
    docker compose up --build
    ```
4.  **Access the APIs:**
    *   Interactive Swagger API docs: `http://localhost:8000/docs`
    *   FastAPI Chat endpoint: `http://localhost:8000/chat`
