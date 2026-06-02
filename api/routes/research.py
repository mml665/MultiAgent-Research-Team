"""Research API routes - create task and hand off to WebSocket."""

import json
from fastapi import APIRouter, HTTPException
from api.models import ResearchRequest, ResearchResponse, TaskListResponse
import db

router = APIRouter(prefix="/api/research", tags=["research"])


@router.post("/start")
async def start_research(req: ResearchRequest):
    """Create a research task and return task_id for WebSocket connection."""
    task_id = db.create_task(req.task)
    return {"task_id": task_id, "task": req.task, "status": "created"}


@router.get("/tasks", response_model=TaskListResponse)
async def list_tasks():
    """List all research tasks."""
    tasks = db.list_tasks()
    return TaskListResponse(
        tasks=[
            ResearchResponse(
                id=t["id"],
                task=t["task"],
                status=t["status"],
                report=t.get("report"),
                subtasks=t.get("subtasks"),
                research_data=t.get("research_data"),
                critique=t.get("critique"),
                draft=t.get("draft"),
                created_at=t.get("created_at"),
            )
            for t in tasks
        ]
    )


@router.get("/tasks/{task_id}", response_model=ResearchResponse)
async def get_task(task_id: int):
    """Get a specific research task."""
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return ResearchResponse(
        id=task["id"],
        task=task["task"],
        status=task["status"],
        report=task.get("report"),
        subtasks=task.get("subtasks"),
        research_data=task.get("research_data"),
        critique=task.get("critique"),
        draft=task.get("draft"),
        created_at=task.get("created_at"),
    )


@router.delete("/tasks/{task_id}")
async def delete_task(task_id: int):
    """Delete a research task."""
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    db.delete_task(task_id)
    return {"detail": "任务已删除"}


@router.post("/tasks/{task_id}/rerun")
async def rerun_task(task_id: int):
    """Create a new task with the same课题 as an existing task."""
    task = db.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    new_task_id = db.create_task(task["task"])
    return {"task_id": new_task_id, "task": task["task"], "status": "created"}
