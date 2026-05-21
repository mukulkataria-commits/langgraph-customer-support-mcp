import os

def get_local_knowledge() -> str:
    """
    This function acts as a simple MCP (Model Context Protocol) provider.
    It reads local files from the 'data' directory to provide context to the agents.
    """
    data_dir = "data"
    context = ""
    
    if not os.path.exists(data_dir):
        return "No local data found."
        
    for filename in os.listdir(data_dir):
        if filename.endswith(".txt"):
            with open(os.path.join(data_dir, filename), "r", encoding="utf-8") as f:
                context += f"\n--- FROM LOCAL FILE: {filename} ---\n"
                context += f.read()
                context += "\n"
                
    return context
