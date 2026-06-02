"""SQLite database for storing research tasks, reports, and app settings."""

import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "research.db"


def get_default_config() -> dict:
    return {
        "model": "qwen3.6-plus",
        "llm_base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "temperature": "0",
        "search_enabled": "true",
        "tavily_topic": "news",
        "tavily_max_results": "5",
        "tavily_search_depth": "advanced",
        "researcher_count": "3",
        "agent_timeout": "900",
        "max_search_rounds": "3",
    }


def get_conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    try:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS research_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                status TEXT DEFAULT 'pending',
                report TEXT,
                subtasks TEXT,
                research_data TEXT,
                critique TEXT,
                draft TEXT,
                created_at TEXT DEFAULT (datetime('now')),
                updated_at TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS app_config (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT DEFAULT (datetime('now'))
            );
        """)

        # Add new columns if they don't exist (migration for existing databases)
        cursor = conn.execute("PRAGMA table_info(research_tasks)")
        existing_cols = {row["name"] for row in cursor.fetchall()}
        for col in ("research_data", "critique", "draft"):
            if col not in existing_cols:
                conn.execute(f"ALTER TABLE research_tasks ADD COLUMN {col} TEXT")

        # Clean stale running tasks
        conn.execute("""
            UPDATE research_tasks
            SET status = 'error', updated_at = datetime('now')
            WHERE status = 'running'
            AND datetime(updated_at, '+30 minutes') < datetime('now')
        """)

        for key, value in get_default_config().items():
            conn.execute(
                "INSERT OR IGNORE INTO app_config (key, value) VALUES (?, ?)",
                (key, value),
            )
        conn.commit()
    finally:
        conn.close()


def create_task(task: str) -> int:
    conn = get_conn()
    try:
        cursor = conn.execute(
            "INSERT INTO research_tasks (task, status) VALUES (?, 'created')",
            (task,),
        )
        task_id = cursor.lastrowid
        conn.commit()
        return task_id
    finally:
        conn.close()


def update_task(task_id: int, **kwargs):
    conn = get_conn()
    try:
        allowed = ("status", "report", "subtasks", "research_data", "critique", "draft")
        sets = []
        values = []
        for key, val in kwargs.items():
            if key in allowed:
                sets.append(f"{key} = ?")
                values.append(val)
        if sets:
            sets.append("updated_at = datetime('now')")
            values.append(task_id)
            conn.execute(
                f"UPDATE research_tasks SET {', '.join(sets)} WHERE id = ?",
                values,
            )
            conn.commit()
    finally:
        conn.close()


def delete_task(task_id: int) -> bool:
    conn = get_conn()
    try:
        cursor = conn.execute("DELETE FROM research_tasks WHERE id = ?", (task_id,))
        deleted = cursor.rowcount > 0
        conn.commit()
        return deleted
    finally:
        conn.close()


def get_task(task_id: int) -> dict | None:
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM research_tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if row:
            return dict(row)
        return None
    finally:
        conn.close()


def list_tasks(limit: int = 50) -> list[dict]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM research_tasks ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def _safe_float(val, default):
    try:
        return float(val)
    except (ValueError, TypeError):
        return float(default)


def _safe_int(val, default, min_val=None, max_val=None):
    try:
        v = int(val)
    except (ValueError, TypeError):
        v = int(default)
    if min_val is not None:
        v = max(min_val, v)
    if max_val is not None:
        v = min(max_val, v)
    return v


def get_config(key: str = None, default=None):
    """Get config value(s). If key is None, return all config as dict."""
    conn = get_conn()
    try:
        if key is not None:
            row = conn.execute(
                "SELECT value FROM app_config WHERE key = ?", (key,)
            ).fetchone()
            return row["value"] if row else default

        defaults = get_default_config()
        rows = conn.execute("SELECT key, value FROM app_config").fetchall()
        raw = {**defaults, **{row["key"]: row["value"] for row in rows}}

        return {
            "model": str(raw.get("model") or defaults["model"]).strip() or defaults["model"],
            "llm_base_url": str(raw.get("llm_base_url") or defaults["llm_base_url"]).strip(),
            "temperature": _safe_float(raw.get("temperature", defaults["temperature"]), defaults["temperature"]),
            "search_enabled": str(raw.get("search_enabled", "true")).lower() == "true",
            "tavily_topic": str(raw.get("tavily_topic", defaults["tavily_topic"])).strip(),
            "tavily_max_results": _safe_int(raw.get("tavily_max_results", defaults["tavily_max_results"]), defaults["tavily_max_results"], 1, 20),
            "tavily_search_depth": str(raw.get("tavily_search_depth", defaults["tavily_search_depth"])).strip(),
            "researcher_count": _safe_int(raw.get("researcher_count", defaults["researcher_count"]), defaults["researcher_count"], 1, 8),
            "agent_timeout": _safe_int(raw.get("agent_timeout", defaults["agent_timeout"]), defaults["agent_timeout"], 60, 3600),
            "max_search_rounds": _safe_int(raw.get("max_search_rounds", defaults["max_search_rounds"]), defaults["max_search_rounds"], 1, 5),
        }
    finally:
        conn.close()


def update_config(updates: dict) -> dict:
    """Update config values and return the full config."""
    config_fields = {
        "model": str, "llm_base_url": str, "temperature": float,
        "search_enabled": str, "tavily_topic": str, "tavily_max_results": int,
        "tavily_search_depth": str, "researcher_count": int,
        "agent_timeout": int, "max_search_rounds": int,
    }
    conn = get_conn()
    try:
        for key, value in updates.items():
            if key not in config_fields:
                continue
            if key == "search_enabled":
                value = "true" if bool(value) else "false"
            elif key == "temperature":
                value = str(max(0.0, min(2.0, _safe_float(value, 0.0))))
            elif key == "researcher_count":
                value = str(_safe_int(value, 3, 1, 8))
            elif key == "agent_timeout":
                value = str(_safe_int(value, 900, 60, 3600))
            elif key == "max_search_rounds":
                value = str(_safe_int(value, 3, 1, 5))
            elif key == "tavily_max_results":
                value = str(_safe_int(value, 5, 1, 20))
            else:
                value = str(value).strip()

            conn.execute(
                """
                INSERT INTO app_config (key, value, updated_at)
                VALUES (?, ?, datetime('now'))
                ON CONFLICT(key) DO UPDATE SET
                    value = excluded.value,
                    updated_at = datetime('now')
                """,
                (key, value),
            )
        conn.commit()
    finally:
        conn.close()
    return get_config()
