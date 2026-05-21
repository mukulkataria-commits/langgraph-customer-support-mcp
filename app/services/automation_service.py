import httpx
from app.core.config import N8N_WEBHOOK_URL

async def trigger_automation(data: dict):
    """
    Sends the AI's final brief to an external automation tool (n8n).
    """
    if not N8N_WEBHOOK_URL or "webhook.site" in N8N_WEBHOOK_URL:
        print("--- AUTOMATION: Skipping webhook (using placeholder) ---")
        return False
        
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(N8N_WEBHOOK_URL, json=data)
            if response.status_code == 200:
                print(f"--- AUTOMATION: Successfully sent to {N8N_WEBHOOK_URL} ---")
                return True
            else:
                print(f"--- AUTOMATION ERROR: Status {response.status_code} ---")
                return False
    except Exception as e:
        print(f"--- AUTOMATION ERROR: {str(e)} ---")
        return False
