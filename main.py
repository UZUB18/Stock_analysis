import os
import sys
from dotenv import load_dotenv
from fuw_agent.graph import create_graph

# Load environment variables
load_dotenv()

def main():
    if "GOOGLE_API_KEY" not in os.environ:
        print("Error: GOOGLE_API_KEY not found in environment. Please set it in .env")
        return

    print("FUW Multi-Agent Framework v2")
    if len(sys.argv) > 1:
        ticker = sys.argv[1].upper()
    else:
        ticker = input("Enter Ticker Symbol (e.g., PLTR): ").upper()

    print(f"Initializing agents for {ticker}...")
    app = create_graph()
    
    initial_state = {"ticker": ticker}
    
    print("Running analysis... (this may take a minute)")
    try:
        final_state = app.invoke(initial_state)
        
        if final_state.get("kill_switch_active"):
            print(f"\n[KILL SWITCH ACTIVATED] Analysis aborter.")
            print(f"Reason: {final_state.get('reason_for_stop')}")
        elif final_state.get("health_score", 100) < 30:
            print("\n[INSOLVENCY RISK DETECTED] Analysis stopped by Accountant.")
            print(f"Health Score: {final_state.get('health_score')}")
        else:
            print("\n" + "="*50)
            print("FINAL INVESTMENT MEMO")
            print("="*50 + "\n")
            print(final_state.get("final_verdict", "No verdict produced."))
            
    except Exception as e:
        print(f"An error occurred during execution: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
