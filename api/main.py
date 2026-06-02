"""FastAPI application with WebSocket support."""

import json
import logging
import os
import time
import traceback
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from api.routes import research, config
from api.ws_manager import ws_manager
from agents.orchestrator import Orchestrator
import db

logger = logging.getLogger(__name__)

# Track running orchestrators for cancellation
_running_tasks: dict[int, Orchestrator] = {}
_start_time = time.time()


def _setup_logging():
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


@asynccontextmanager
async def lifespan(app):
    _setup_logging()
    db.init_db()
    logger.info("Application started")
    yield
    logger.info("Application shutting down")


app = FastAPI(title="Multi-Agent Research Team", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error("Unhandled exception: %s\n%s", exc, traceback.format_exc())
    return JSONResponse(
        status_code=500,
        content={"error": str(exc), "type": type(exc).__name__},
    )


app.include_router(research.router)
app.include_router(config.router)


@app.get("/")
def root():
    return {"message": "Multi-Agent Research Team API", "docs": "/docs"}


@app.get("/health")
def health():
    try:
        conn = db.get_conn()
        conn.execute("SELECT 1")
        conn.close()
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "healthy" if db_ok else "degraded",
        "version": "0.2.0",
        "uptime_seconds": round(time.time() - _start_time, 1),
        "database": "ok" if db_ok else "error",
    }


@app.websocket("/ws/research/{task_id}")
async def websocket_research(websocket: WebSocket, task_id: int):
    """WebSocket endpoint for real-time research updates."""
    await ws_manager.connect(task_id, websocket)

    try:
        while True:
            msg = await websocket.receive_text()
            try:
                data = json.loads(msg)
            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "agent": "system", "status": "error",
                    "message": "消息格式错误"
                }))
                continue

            action = data.get("action")

            if action == "start":
                # Prevent duplicate starts
                if task_id in _running_tasks:
                    await websocket.send_text(json.dumps({
                        "agent": "system", "status": "error",
                        "message": "该任务已在运行中"
                    }))
                    continue

                task_text = data.get("task", "")
                if not task_text or not task_text.strip():
                    await websocket.send_text(json.dumps({
                        "agent": "system", "status": "error", "message": "课题不能为空"
                    }))
                    continue
                if len(task_text) > 2000:
                    await websocket.send_text(json.dumps({
                        "agent": "system", "status": "error", "message": "课题长度不能超过2000字"
                    }))
                    continue

                orchestrator = Orchestrator(config=db.get_config())
                _running_tasks[task_id] = orchestrator
                db.update_task(task_id, status="running")

                async def push(update: dict):
                    await ws_manager.send(task_id, update)

                try:
                    report = await orchestrator.run(task_text, push=push, task_id=task_id)
                    db.update_task(task_id, status="done", report=report)
                except Exception as e:
                    logger.error("研究任务失败 [task_id=%d]: %s\n%s", task_id, e, traceback.format_exc())
                    db.update_task(task_id, status="error")
                    try:
                        error_msg = f"研究过程发生错误: {type(e).__name__}"
                        await websocket.send_text(json.dumps({
                            "agent": "system", "status": "error",
                            "message": error_msg
                        }))
                    except Exception:
                        pass
                finally:
                    _running_tasks.pop(task_id, None)

            elif action == "cancel":
                orchestrator = _running_tasks.get(task_id)
                if orchestrator:
                    orchestrator.cancel()
                    db.update_task(task_id, status="cancelled")
                    await websocket.send_text(json.dumps({
                        "agent": "system", "status": "cancelled",
                        "message": "正在取消任务..."
                    }))
                else:
                    await websocket.send_text(json.dumps({
                        "agent": "system", "status": "error",
                        "message": "没有正在运行的任务"
                    }))

            else:
                await websocket.send_text(json.dumps({
                    "agent": "system", "status": "error", "message": "未知操作"
                }))

    except WebSocketDisconnect:
        ws_manager.disconnect(task_id, websocket)
    except Exception as e:
        logger.error("WebSocket 异常 [task_id=%d]: %s", task_id, e)
        try:
            await websocket.send_text(json.dumps({
                "agent": "system", "status": "error",
                "message": f"连接异常: {type(e).__name__}"
            }))
        except Exception:
            pass
        ws_manager.disconnect(task_id, websocket)
    finally:
        _running_tasks.pop(task_id, None)
