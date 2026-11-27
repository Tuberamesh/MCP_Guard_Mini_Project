import sqlite3
import json
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "mcp_guard.db")

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Audit log table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS audit_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT NOT NULL,
        agent_id TEXT NOT NULL,
        agent_role TEXT NOT NULL,
        tool_name TEXT NOT NULL,
        arguments TEXT NOT NULL,
        decision TEXT NOT NULL,
        reason TEXT,
        execution_output TEXT
    )
    """)
    
    # Agents table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS agents (
        agent_id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        is_active INTEGER DEFAULT 1
    )
    """)
    
    # Default mock agents
    cursor.execute("INSERT OR IGNORE INTO agents VALUES ('agent_researcher', 'Research Agent', 'analyst', 1)")
    cursor.execute("INSERT OR IGNORE INTO agents VALUES ('agent_dev', 'Developer Agent', 'developer', 1)")
    cursor.execute("INSERT OR IGNORE INTO agents VALUES ('agent_guest', 'Guest/External Agent', 'guest', 1)")
    
    conn.commit()
    conn.close()

def log_audit(agent_id, agent_role, tool_name, arguments, decision, reason, output=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
    INSERT INTO audit_logs (timestamp, agent_id, agent_role, tool_name, arguments, decision, reason, execution_output)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        datetime.utcnow().isoformat(),
        agent_id,
        agent_role,
        tool_name,
        json.dumps(arguments),
        decision,
        reason,
        str(output) if output is not None else ""
    ))
    conn.commit()
    conn.close()

def get_recent_logs(limit=100):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT ?", (limit,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows

def get_stats():
    conn = get_connection()
    cursor = conn.cursor()
    
    # Tool execution evaluations only (ALLOWED + BLOCKED)
    cursor.execute("SELECT COUNT(*) AS allowed FROM audit_logs WHERE decision = 'ALLOWED'")
    allowed = cursor.fetchone()["allowed"]
    
    cursor.execute("SELECT COUNT(*) AS blocked FROM audit_logs WHERE decision = 'BLOCKED'")
    blocked = cursor.fetchone()["blocked"]

    # Total evaluated requests = allowed + blocked (excludes admin policy updates)
    total = allowed + blocked
    
    block_rate = round((blocked / total * 100), 1) if total > 0 else 0.0

    # Also count admin policy changes separately for completeness
    cursor.execute("SELECT COUNT(*) AS policy_changes FROM audit_logs WHERE decision = 'POLICY_CHANGE'")
    policy_changes = cursor.fetchone()["policy_changes"]

    conn.close()
    return {
        "total": total,
        "allowed": allowed,
        "blocked": blocked,
        "block_rate": block_rate,
        "policy_changes": policy_changes
    }

def get_agents():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM agents")
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return rows
