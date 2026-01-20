from fuw_agent.graph import create_graph
from dotenv import load_dotenv
import json

load_dotenv()

def run_test():
    print("Initializing Graph...")
    app = create_graph()
    
    ticker = "PLTR"
    print(f"Running Agent on {ticker}...")
    
    # We can inject a mocked Orchestrator/Gatherer state if we want to speed it up,
    # but let's run the full thing to be safe, relying on our new cache to make it fast if we re-run.
    
    result = app.invoke({"ticker": ticker})
    
    with open("verification_output.txt", "w", encoding="utf-8") as f:
        f.write("=== SKEPTIC OUTPUT (Structured) ===\n")
        bear_thesis = result.get("bear_thesis")
        f.write(json.dumps(bear_thesis, indent=2))
        f.write("\n\n=== SYNTHESIZER OUTPUT (Final Memo) ===\n")
        f.write(result.get("final_verdict"))
    print("Done writing to verification_output.txt")

if __name__ == "__main__":
    run_test()
