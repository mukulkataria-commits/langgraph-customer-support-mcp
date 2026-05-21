import json
import os
from mcp.server.fastmcp import FastMCP

# Create an MCP server instance
mcp = FastMCP("Customer Database Server")

# Get the absolute path to our mock database file
DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "mock_db.json")

# Define a tool that the AI can call via MCP
@mcp.tool()
def get_customer_info(user_id: str) -> str:
    """Fetch customer details from the database using their user_id."""
    try:
        with open(DB_PATH, "r") as file:
            db = json.load(file)
        
        user_info = db.get(user_id)
        if user_info:
            return json.dumps(user_info, indent=2)
        else:
            return f"No customer found with ID: {user_id}"
    except Exception as e:
        return f"Database error: {str(e)}"

# This allows us to run the server standalone if needed
if __name__ == "__main__":
    mcp.run()