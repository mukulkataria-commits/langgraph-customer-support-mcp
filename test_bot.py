import httpx
import asyncio

async def run_test():
    print("Sending message to the AI...")
    
    # We are simulating what n8n or Zendesk would do: sending a POST request to our API
    url = "http://127.0.0.1:8000/chat"
    payload = {
        "message": "Hello, my ID is user_123. Can you tell me what my recent ticket was about?"
    }
    
    try:
        async with httpx.AsyncClient(timeout=120.0, trust_env=False) as client:
            response = await client.post(url, json=payload)
            
            print("\n=== AI RESPONSE ===")
            print(response.json()["response"])
            print("===================")
            
    except Exception as e:
        import traceback
        print(f"\nError: Could not connect to the server. Is it running? ({repr(e)})")
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(run_test())