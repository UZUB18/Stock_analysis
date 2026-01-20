
import os
import json
import time
import asyncio
import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

# Import Agent Graph
from fuw_agent.graph import create_graph

load_dotenv()

app = FastAPI(title="FUW Multi-Agent Backend")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000", "http://127.0.0.1:3000"],  # Vite ports
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

HISTORY_DB = ".run_history.db"

# --- Database Helpers ---
def get_db_connection():
    conn = sqlite3.connect(HISTORY_DB)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS run_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticker TEXT,
                run_date TEXT,
                run_time TEXT,
                mode TEXT,
                duration TEXT,
                health_score INTEGER,
                verdict TEXT,
                final_report TEXT,
                metadata TEXT
            )
        """)
        conn.commit()

init_db()

# --- Pydantic Models ---
class RunHistoryItem(BaseModel):
    id: int
    ticker: str
    run_date: str
    run_time: str
    mode: str
    duration: str
    health_score: Optional[int]
    verdict: Optional[str]

# --- WebSocket Endpoint ---
@app.websocket("/ws/analyze")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    try:
        # 1. Wait for initial configuration (ticker, mode)
        data = await websocket.receive_json()
        ticker = data.get("ticker", "PLTR").upper()
        mode = data.get("mode", "deep") # fast/deep (currently unused by graph logic directly, but useful for metadata)
        
        print(f"[WS] Connection for {ticker} ({mode})")
        
        # 2. Initialize Graph
        graph = create_graph()
        initial_state = {"ticker": ticker}
        
        run_start = time.time()
        health_score = None
        final_report = None
        
        # 3. Stream Events
        # Track state for UI coordination
        completed_agents = set()
        
        # Initial: Orchestrator always starts immediately
        await websocket.send_json({ "type": "AGENT_START", "agentId": "orchestrator", "timestamp": int(time.time() * 1000) })

        async for event in graph.astream(initial_state):
            for agent_name, agent_output in event.items():
                timestamp = int(time.time() * 1000)
                completed_agents.add(agent_name)
                
                # 1. Send Agent Complete
                await websocket.send_json({
                    "type": "AGENT_COMPLETE",
                    "agentId": agent_name,
                    "output": agent_output,
                    "timestamp": timestamp
                })
                
                # 2. Capture specific data for history
                if agent_name == "accountant" and isinstance(agent_output, dict):
                    health_score = agent_output.get("health_score")
                    await websocket.send_json({ "type": "HEALTH_UPDATE", "score": health_score, "timestamp": timestamp })
                
                if agent_name == "synthesizer" and isinstance(agent_output, dict):
                     final_report = agent_output.get("final_verdict")

                # 3. Infer NEXT agent start (UI Coordination)
                next_starts = []
                if agent_name == "orchestrator":
                    next_starts = ["gatherer"]
                elif agent_name == "gatherer":
                    next_starts = ["accountant"]
                elif agent_name == "accountant":
                    next_starts = ["detective", "skeptic"]
                elif agent_name in ["detective", "skeptic"]:
                    # Synthesizer starts only when BOTH detective and skeptic are done
                    if "detective" in completed_agents and "skeptic" in completed_agents:
                        next_starts = ["synthesizer"]
                
                for next_agent in next_starts:
                    await websocket.send_json({
                        "type": "AGENT_START",
                        "agentId": next_agent,
                        "timestamp": int(time.time() * 1000)
                    })


        # 4. Finalize
        # Save to DB
        duration_sec = time.time() - run_start
        duration = f"{duration_sec:.1f}s"
        
        verdict = "BUY" if final_report and "BUY" in final_report.upper()[:200] else \
                  "WATCH" if final_report and "WATCH" in final_report.upper()[:200] else \
                  "AVOID" if final_report and "AVOID" in final_report.upper()[:200] else None
        
        if final_report: # Only save if we got a result
            with get_db_connection() as conn:
                conn.execute("""
                    INSERT INTO run_history (ticker, run_date, run_time, mode, duration, health_score, verdict, final_report, metadata)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticker,
                    datetime.now().strftime("%Y-%m-%d"),
                    datetime.now().strftime("%H:%M:%S"),
                    mode.title(),
                    duration,
                    health_score,
                    verdict,
                    final_report,
                    json.dumps({"agents_completed": ["all"]}) # Simplified metadata
                ))
                conn.commit()

        await websocket.send_json({
            "type": "WORKFLOW_COMPLETE",
            "timestamp": int(time.time() * 1000)
        })

    except WebSocketDisconnect:
        print("[WS] Client disconnected")
    except Exception as e:
        print(f"[WS] Error: {e}")
        await websocket.send_json({
            "type": "ERROR",
            "message": str(e),
            "timestamp": int(time.time() * 1000)
        })
        await websocket.close()

# --- REST Endpoints ---

@app.get("/history", response_model=List[RunHistoryItem])
def get_history():
    with get_db_connection() as conn:
        cursor = conn.execute("""
            SELECT id, ticker, run_date, run_time, mode, duration, health_score, verdict 
            FROM run_history 
            ORDER BY id DESC LIMIT 50
        """)
        items = [dict(row) for row in cursor.fetchall()]
        return items

@app.get("/history/{run_id}")
def get_run_details(run_id: int):
    with get_db_connection() as conn:
        cursor = conn.execute("SELECT * FROM run_history WHERE id = ?", (run_id,))
        row = cursor.fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Run not found")
        return dict(row)

@app.delete("/history/{run_id}")
def delete_run(run_id: int):
    with get_db_connection() as conn:
        conn.execute("DELETE FROM run_history WHERE id = ?", (run_id,))
        conn.commit()
    return {"status": "success"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
