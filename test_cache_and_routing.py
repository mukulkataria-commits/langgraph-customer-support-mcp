import time
import unittest.mock as mock
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def run_tests():
    print("======================================================================")
    print("         STARTING CACHING & MODEL ROUTING INTEGRATION TESTS           ")
    print("======================================================================\n")

    # ======================================================================
    # TEST CASE 1: Simple Task routing, Cache Miss vs. Cache Hit, and Latency
    # ======================================================================
    print("--- TEST CASE 1: Simple Task Caching & Latency Performance ---")
    payload_simple = {"message": "Hello! I have a general question about my customer account. Can you say hi?"}
    
    # Miss
    print("Sending Query 1 (Expect Cache Miss)...")
    start1 = time.perf_counter()
    response1 = client.post("/chat", json=payload_simple)
    latency_actual1 = (time.perf_counter() - start1) * 1000
    res1 = response1.json()
    print(f"Response 1: {res1}")
    
    assert response1.status_code == 200, f"Expected 200 but got {response1.status_code}"
    assert res1["cache_hit"] is False, "Expected first call to be cache miss"
    assert res1["routed_to"] == "simple", f"Expected routing to 'simple' but got '{res1['routed_to']}'"
    
    # Hit
    print("\nSending Query 2 (Expect Cache Hit)...")
    start2 = time.perf_counter()
    response2 = client.post("/chat", json=payload_simple)
    latency_actual2 = (time.perf_counter() - start2) * 1000
    res2 = response2.json()
    print(f"Response 2: {res2}")
    
    assert response2.status_code == 200
    assert res2["cache_hit"] is True, "Expected second call to be cache hit"
    assert res2["routed_to"] == "simple"
    
    print("\n--- Latency Breakdown ---")
    print(f"First request (Miss) reported: {res1['latency_ms']} ms | Actual: {latency_actual1:.2f} ms")
    print(f"Second request (Hit) reported: {res2['latency_ms']} ms | Actual: {latency_actual2:.2f} ms")
    ratio = res1['latency_ms'] / max(res2['latency_ms'], 0.01)
    print(f"--> Cache Speedup: {ratio:.1f}x faster response!")
    
    # ======================================================================
    # TEST CASE 2: Complex Task Routing & Human Approval Mocking
    # ======================================================================
    print("\n\n--- TEST CASE 2: Complex Task Routing (LangGraph) & Human Approval ---")
    payload_complex = {
        "message": "My User ID is USR-101. The machine crashes with a 4K resolution crash and needs a 512MB memory buffer fix.",
        "framework": "langgraph"
    }
    
    print("Sending Query 3 (Expect Complex Routing, mock human approval as 'yes')...")
    # Since complex runs human approval node using builtins.input, we mock it to auto-approve "yes"
    with mock.patch("builtins.input", side_effect=["yes"]):
        response3 = client.post("/chat", json=payload_complex)
        
    res3 = response3.json()
    print(f"Response 3: {res3}")
    
    assert response3.status_code == 200
    assert res3["routed_to"] == "complex", f"Expected routing to 'complex' but got '{res3['routed_to']}'"
    assert res3["cache_hit"] is False
    
    # Now check if the complex result is also cached
    print("\nSending Query 4 (Expect Cached Complex response)...")
    response4 = client.post("/chat", json=payload_complex)
    res4 = response4.json()
    print(f"Response 4 (cached): {res4}")
    
    assert response4.status_code == 200
    assert res4["cache_hit"] is True, "Expected complex cache hit"
    assert res4["routed_to"] == "complex"
    
    # ======================================================================
    # TEST CASE 3: CrewAI Flow Caching & Latency (Question 1, 21 Integration)
    # ======================================================================
    print("\n\n--- TEST CASE 3: CrewAI Role-Based Multi-Agent Workflow ---")
    payload_crew = {
        "message": "My User ID is USR-101. I got a 4K crash and need help.",
        "framework": "crewai"
    }
    
    print("Sending CrewAI Request (Expect Cache Miss)...")
    # Call CrewAI. Since it might fallback to direct LLM if package is not locally installed yet,
    # either return route represents crewai (complex/fallback) which is valid
    response5 = client.post("/chat", json=payload_crew)
    res5 = response5.json()
    print(f"Response 5: {res5}")
    
    assert response5.status_code == 200
    assert "crewai" in res5["routed_to"], f"Expected routed_to to contain 'crewai' but got '{res5['routed_to']}'"
    assert res5["cache_hit"] is False
    
    print("\nSending CrewAI Request again (Expect Cache Hit)...")
    response6 = client.post("/chat", json=payload_crew)
    res6 = response6.json()
    print(f"Response 6 (cached): {res6}")
    
    assert response6.status_code == 200
    assert res6["cache_hit"] is True, "Expected CrewAI response to be cached"
    assert "crewai" in res6["routed_to"]
    
    print("\n======================================================================")
    print("                ALL TESTS PASSED SUCCESSFULLY!                        ")
    print("======================================================================")

if __name__ == "__main__":
    run_tests()
