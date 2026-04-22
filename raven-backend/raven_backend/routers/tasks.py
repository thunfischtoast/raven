from fastapi import APIRouter, Query

from raven_backend.database import SessionDep, get_background_task, read_background_tasks
from raven_backend.models import TaskStatus, TaskStatusResponse

router = APIRouter(prefix="/tasks", tags=["Background Tasks"])


@router.get("/", response_model=dict)
def get_background_tasks(
    session: SessionDep,
    offset: int = 0,
    limit: int = Query(default=50, le=100),
    status: TaskStatus | None = None,
):
    """Get list of background tasks with optional status filter"""
    tasks, total = read_background_tasks(session=session, offset=offset, limit=limit, status=status)

    task_responses = [
        TaskStatusResponse(
            id=task.id,
            task_type=task.task_type,
            status=task.status,
            created_at=task.created_at,
            started_at=task.started_at,
            completed_at=task.completed_at,
            error_message=task.error_message,
            progress=task.progress,
            total_items=task.total_items,
            processed_items=task.processed_items,
            task_metadata=task.task_metadata,
        )
        for task in tasks
    ]

    return {"total": total, "count": len(task_responses), "offset": offset, "tasks": task_responses}


@router.get("/{task_id}", response_model=TaskStatusResponse)
def get_task_status(task_id: str, session: SessionDep):
    """Get status of a specific background task"""
    task = get_background_task(task_id, session)

    return TaskStatusResponse(
        id=task.id,
        task_type=task.task_type,
        status=task.status,
        created_at=task.created_at,
        started_at=task.started_at,
        completed_at=task.completed_at,
        error_message=task.error_message,
        progress=task.progress,
        total_items=task.total_items,
        processed_items=task.processed_items,
        task_metadata=task.task_metadata,
    )
