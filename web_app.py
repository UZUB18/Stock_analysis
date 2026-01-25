"""
FUW Multi-Agent Framework - Executive Briefing Web Application
Flask-based server with SSE for real-time agent updates
"""

import os
import json
import time
import queue
import threading
import sqlite3
from datetime import datetime
from flask import Flask, render_template, Response, request, jsonify, stream_with_context
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import the agent framework
from fuw_agent.graph import create_graph
from fuw_agent.nodes import agent_follow_up

app = Flask(__name__)
app.secret_key = os.environ.get('FLASK_SECRET_KEY', 'fuw-executive-briefing-2026')

# --- History Database Functions (reused from app.py) ---
HISTORY_DB = ".run_history.db"

def init_history_db():
    """Initialize the history database."""
    with sqlite3.connect(HISTORY_DB) as conn:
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

def save_run_to_history(ticker, metadata, final_report, health_score=None, verdict=None):
    """Save a completed run to history."""
    with sqlite3.connect(HISTORY_DB) as conn:
        conn.execute("""
            INSERT INTO run_history (ticker, run_date, run_time, mode, duration, health_score, verdict, final_report, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            ticker,
            datetime.now().strftime("%Y-%m-%d"),
            datetime.now().strftime("%H:%M:%S"),
            metadata.get("mode", "Deep"),
            metadata.get("duration", "N/A"),
            health_score,
            verdict,
            final_report or "",
            json.dumps(metadata)
        ))
        conn.commit()

def get_run_history(limit=50):
    """Get recent run history."""
    with sqlite3.connect(HISTORY_DB) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("""
            SELECT id, ticker, run_date, run_time, mode, duration, health_score, verdict
            FROM run_history 
            ORDER BY id DESC 
            LIMIT ?
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]

def get_run_details(run_id):
    """Get full details of a specific run."""
    with sqlite3.connect(HISTORY_DB) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.execute("""
            SELECT ticker, run_date, run_time, mode, duration, health_score, verdict, final_report, metadata
            FROM run_history 
            WHERE id = ?
        """, (run_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

# Initialize database
init_history_db()

# --- SSE Event Queue Manager ---
class AnalysisManager:
    """Manages analysis runs with streaming updates"""
    
    def __init__(self):
        self.active_queues = {}
    
    def create_queue(self, ticker):
        """Create a new event queue for a ticker analysis"""
        q = queue.Queue()
        self.active_queues[ticker] = q
        return q
    
    def get_queue(self, ticker):
        """Get the queue for a ticker"""
        return self.active_queues.get(ticker)
    
    def remove_queue(self, ticker):
        """Remove the queue for a ticker"""
        if ticker in self.active_queues:
            del self.active_queues[ticker]
    
    def send_event(self, ticker, event_type, data):
        """Send an event to the ticker's queue"""
        q = self.get_queue(ticker)
        if q:
            q.put((event_type, data))

analysis_manager = AnalysisManager()

# Agent order for progress tracking
AGENT_ORDER = ['orchestrator', 'gatherer', 'accountant', 'detective', 'skeptic', 'synthesizer']

def run_analysis_thread(ticker, q, mode="deep"):
    """Run the analysis in a background thread and send updates to queue"""
    graph = create_graph()
    initial_state = {"ticker": ticker}
    
    run_start = time.time()
    metadata = {
        "ticker": ticker,
        "mode": "Fast" if str(mode).lower() == "fast" else "Deep",
        "start_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "agents_completed": [],
        "errors": []
    }
    
    health_score = None
    final_result = None
    computed_metrics = None
    growth_drivers = None
    forensic_flags = []
    qualitative_report = None
    qualitative_dimensions = None
    qualitative_unfair_advantage = None
    bear_thesis = None
    skeptic_alerts = None
    
    try:
        # Cosmetic UI pacing (does not change model behavior)
        ui_delay = 0.12 if str(mode).lower() == "fast" else 0.30

        for event in graph.stream(initial_state):
            for agent_name, agent_output in event.items():
                # Track progress
                metadata["agents_completed"].append(agent_name)
                agent_index = AGENT_ORDER.index(agent_name) if agent_name in AGENT_ORDER else 0
                progress = int(((agent_index + 1) / len(AGENT_ORDER)) * 100)
                
                # Extract important data from agent outputs
                if isinstance(agent_output, dict):
                    # Health score from accountant
                    if agent_name == "accountant":
                        health_score = agent_output.get("health_score")
                        computed_metrics = agent_output.get("computed_metrics", {})
                        forensic_flags = agent_output.get("forensic_flags", [])
                        growth_drivers = agent_output.get("growth_drivers")
                    
                    # Qualitative report from detective
                    if agent_name == "detective":
                        qualitative_report = agent_output.get("qualitative_report", "")
                        qualitative_dimensions = agent_output.get("qualitative_dimensions")
                        qualitative_unfair_advantage = agent_output.get("qualitative_unfair_advantage")
                    
                    # Bear thesis from skeptic
                    if agent_name == "skeptic":
                        bear_thesis = agent_output.get("bear_thesis", "")
                        skeptic_alerts = agent_output.get("skeptic_alerts")
                    
                    # Final verdict from synthesizer
                    if agent_name == "synthesizer":
                        final_result = agent_output.get("final_verdict")
                
                # Send progress update
                q.put(('message', {
                    'agent': agent_name,
                    'status': 'complete',
                    'progress': progress
                }))
                
                # Small delay for UI effect
                time.sleep(ui_delay)
        
        # Calculate duration
        duration = f"{time.time() - run_start:.1f}s"
        metadata["duration"] = duration
        if qualitative_dimensions:
            metadata["qualitative_dimensions"] = qualitative_dimensions
        if qualitative_unfair_advantage:
            metadata["qualitative_unfair_advantage"] = qualitative_unfair_advantage
        if growth_drivers:
            metadata["growth_drivers"] = growth_drivers
        if skeptic_alerts:
            metadata["skeptic_alerts"] = skeptic_alerts
        
        # Determine verdict category
        verdict_text = None
        if final_result:
            upper_result = str(final_result).upper()[:200]
            if "BUY" in upper_result or "ACCUMULATE" in upper_result:
                verdict_text = "BUY"
            elif "WATCH" in upper_result or "HOLD" in upper_result:
                verdict_text = "WATCH"
            elif "AVOID" in upper_result or "SELL" in upper_result:
                verdict_text = "AVOID"
        
        # Save to history
        save_run_to_history(ticker, metadata, final_result, health_score, verdict_text)
        
        # Send complete event with all data
        q.put(('complete', {
            'ticker': ticker,
            'health_score': health_score,
            'computed_metrics': computed_metrics,
            'growth_drivers': growth_drivers,
            'forensic_flags': forensic_flags,
            'qualitative_report': qualitative_report,
            'qualitative_dimensions': qualitative_dimensions,
            'qualitative_unfair_advantage': qualitative_unfair_advantage,
            'bear_thesis': bear_thesis,
            'skeptic_alerts': skeptic_alerts,
            'final_verdict': final_result,
            'duration': duration,
            'verdict': verdict_text,
            'mode': metadata.get("mode", "Deep")
        }))
        
    except Exception as e:
        metadata["errors"].append(str(e))
        metadata["duration"] = f"{time.time() - run_start:.1f}s"
        save_run_to_history(ticker, metadata, None, health_score, "ERROR")
        q.put(('error', {'message': str(e)}))
    
    finally:
        # Signal end of stream
        q.put(('end', None))

# --- Routes ---

@app.route('/')
def index():
    """Serve the main executive briefing page"""
    return render_template('index.html')

@app.route('/api/analyze/<ticker>')
def analyze(ticker):
    """Stream analysis updates via SSE"""
    ticker = ticker.upper().strip()
    mode = request.args.get('mode', 'deep').strip().lower()
    if mode not in {"fast", "deep"}:
        mode = "deep"
    
    if not ticker or len(ticker) > 10:
        return jsonify({'error': 'Invalid ticker symbol'}), 400
    
    # Check for API key
    if "GOOGLE_API_KEY" not in os.environ:
        return jsonify({'error': 'GOOGLE_API_KEY not configured'}), 500
    
    def generate():
        # Create queue for this analysis
        q = analysis_manager.create_queue(ticker)
        
        # Start analysis in background thread
        thread = threading.Thread(target=run_analysis_thread, args=(ticker, q, mode))
        thread.daemon = True
        thread.start()
        
        # Stream events from queue
        while True:
            try:
                event_type, data = q.get(timeout=120)  # 2 minute timeout
                
                if event_type == 'end':
                    break
                elif event_type == 'error':
                    yield f'event: error\ndata: {json.dumps(data)}\n\n'
                    break
                elif event_type == 'complete':
                    yield f'event: complete\ndata: {json.dumps(data)}\n\n'
                elif event_type == 'message':
                    yield f'data: {json.dumps(data)}\n\n'
                    
            except queue.Empty:
                # Timeout - send keepalive
                yield f': keepalive\n\n'
        
        # Cleanup
        analysis_manager.remove_queue(ticker)
    
    return Response(
        stream_with_context(generate()),
        mimetype='text/event-stream',
        headers={
            'Cache-Control': 'no-cache',
            'Connection': 'keep-alive',
            'X-Accel-Buffering': 'no'
        }
    )

@app.route('/api/follow-up', methods=['POST'])
def follow_up():
    """Handle follow-up questions to agents"""
    data = request.get_json()
    
    agent_type = data.get('agent', 'synthesizer')
    ticker = data.get('ticker', '')
    question = data.get('question', '')
    context = data.get('context', '')
    metrics = data.get('metrics', {})
    
    if not ticker or not question:
        return jsonify({'error': 'Missing required fields'}), 400
    
    try:
        response = agent_follow_up(
            agent_type=agent_type,
            ticker=ticker,
            original_context=context,
            computed_metrics=metrics,
            user_question=question
        )
        return jsonify({'response': response})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/history')
def history():
    """Get analysis history"""
    limit = request.args.get('limit', 50, type=int)
    runs = get_run_history(limit)
    return jsonify(runs)

@app.route('/api/history/<int:run_id>')
def history_detail(run_id):
    """Get details of a specific run"""
    run = get_run_details(run_id)
    if run:
        return jsonify(run)
    return jsonify({'error': 'Run not found'}), 404

# --- Main ---

if __name__ == '__main__':
    print("\n" + "="*60)
    print("  FUW Executive Briefing - Multi-Agent Framework v2")
    print("="*60)
    print("\n  Starting server at http://localhost:5000")
    print("  Press Ctrl+C to stop\n")
    
    # Check for API key
    if "GOOGLE_API_KEY" not in os.environ:
        print("  ⚠️  WARNING: GOOGLE_API_KEY not found in environment!")
        print("     Please set it in .env file\n")
    else:
        print("  ✅ GOOGLE_API_KEY configured")
    
    print("="*60 + "\n")
    
    app.run(debug=True, port=5000, threaded=True)
