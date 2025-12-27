from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
import sqlite3 


# NOTES #
'''
Created by : Jayven Mason
Date       : December 27, 2025
Description: A simple task management API using FastAPI and SQLite.

'''

#Initializing FastAPI app

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],)

class TaskCreate(BaseModel):
    name: str
    description: str
    due_date: Optional[str] = None

class Task(BaseModel):
    id: int
    name: str
    description: str
    due_date: Optional[str] = None
    done: bool = False

class TaskUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    due_date: Optional[str] = None
    done: Optional[bool] = None

DB_NAME = "tasks.db"

def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            description TEXT,
            due_date TEXT,
            done BOOLEAN NOT NULL DEFAULT 0 CHECK (done IN (0, 1))
        )
    ''')
    conn.commit()
    conn.close()
init_db()

@app.post("/tasks/", response_model=Task)
def create_task(task: TaskCreate):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute(
        '''
        INSERT INTO tasks (name, description, due_date, done)
        VALUES (?, ?, ?, ?)
        ''',
        (task.name, task.description, task.due_date, 0),  # 0 = False
    )
    conn.commit()
    new_id = cursor.lastrowid
    conn.close()

    return Task(
        id=new_id,
        name=task.name,
        description=task.description,
        due_date=task.due_date,
        done=False,
    )

@app.get("/tasks/", response_model=List[Task])
def get_tasks():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM tasks')
    rows = cursor.fetchall()
    tasks = []
    for row in rows:
        tasks.append(Task(
            id=row[0],
            name=row[1],
            description=row[2],
            due_date=row[3],
            done=bool(row[4])
        ))
    conn.close()
    return tasks

@app.patch("/tasks/{task_id}", response_model=Task)
def update_task(task_id: int, task: TaskUpdate):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''SELECT * FROM tasks WHERE id=?''', (task_id,))
    row = cursor.fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Task not found")
    
    existing_task = Task(
        id=row[0],
        name=row[1],
        description=row[2],
        due_date=row[3],
        done=bool(row[4])
    )

    updated_task = existing_task.copy(
            update=task.dict(exclude_unset=True)
        )

    cursor.execute('''
        UPDATE tasks
        SET name=?, description=?, due_date=?, done=?
        WHERE id=?
    ''', (updated_task.name, updated_task.description, updated_task.due_date, updated_task.done, task_id))
    conn.commit()
    conn.close()
    return updated_task

@app.delete("/tasks/{task_id}")
def delete_task(task_id: int):
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM tasks WHERE id=?', (task_id,))
    conn.commit()
    conn.close()
    return {"message": "Task Deleted"}
# To run the app, use the command: uvicorn main:app --reload