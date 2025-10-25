from typing import Annotated, List, Optional

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

api = FastAPI(title="Todos API with Pydantic")


# -----------------------------
# Pydantic Schemas (v2 style)
# -----------------------------
class TodoBase(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=50, description="Short title")]
    description: Annotated[Optional[str], Field(default=None, max_length=200)]


class TodoCreate(TodoBase):
    pass


class TodoUpdate(BaseModel):
    # All fields optional for PATCH-like behavior in PUT
    name: Annotated[Optional[str], Field(default=None, min_length=1, max_length=50)]
    description: Annotated[Optional[str], Field(default=None, max_length=200)]


class TodoOut(TodoBase):
    id: int


# -----------------------------
# In-memory "DB"
# -----------------------------
todos: List[TodoOut] = [
    TodoOut(id=1, name="first", description="sth"),
    TodoOut(id=2, name="sec", description="scc"),
    TodoOut(id=3, name="thi", description="sth"),
    TodoOut(id=4, name="last", description="sth"),
]


def _next_id() -> int:
    return (max(t.id for t in todos) + 1) if todos else 1


def _find_index(todo_id: int) -> int:
    for i, t in enumerate(todos):
        if t.id == todo_id:
            return i
    return -1


# -----------------------------
# Routes
# -----------------------------
@api.get("/", response_model=dict)
def index():
    return {"message": "Hello, word!"}


@api.get("/todos/{todo_id}", response_model=TodoOut)
def get_todo(todo_id: int):
    idx = _find_index(todo_id)
    if idx == -1:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todos[idx]


@api.get("/todos", response_model=List[TodoOut])
def get_all_todos(limit_todos: Annotated[Optional[int], Query(ge=1, le=100)] = None):
    return todos[:limit_todos] if limit_todos else todos


@api.post("/todos", response_model=TodoOut, status_code=201)
def create_todo(payload: TodoCreate):
    new_item = TodoOut(
        id=_next_id(), name=payload.name, description=payload.description
    )
    todos.append(new_item)
    return new_item


@api.put("/todos/{todo_id}", response_model=TodoOut)
def update_todo(todo_id: int, payload: TodoUpdate):
    idx = _find_index(todo_id)
    if idx == -1:
        raise HTTPException(status_code=404, detail="Todo not found")

    # Ensure at least one field provided
    if payload.name is None and payload.description is None:
        raise HTTPException(
            status_code=422, detail="Provide at least one field to update"
        )

    # Update only provided fields
    current = todos[idx]
    updated = current.model_copy(
        update={
            "name": payload.name if payload.name is not None else current.name,
            "description": (
                payload.description
                if payload.description is not None
                else current.description
            ),
        }
    )
    todos[idx] = updated
    return updated


@api.delete("/todos/{todo_id}", response_model=TodoOut)
def delete_todo(todo_id: int):
    idx = _find_index(todo_id)
    if idx == -1:
        raise HTTPException(status_code=404, detail="Todo not found")
    return todos.pop(idx)


# python3 -m venv venv
# source venv/bin/activate
# pip freeze > requirements.txt
# pip install -r requirements.txt
# uvicorn main:api --reload
