import os
from fastapi import FastAPI, HTTPException, UploadFile, Form, File
import httpx, json, time, shutil
from typing import List
from fastapi.responses import JSONResponse, StreamingResponse
from .tasks import process_books_excel
from celery.result import AsyncResult


from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPIStreamingResponse(title="Books Service")
UPLOAD_DIR = "/tmp"
os.makedirs(UPLOAD_DIR, exist_ok=True)
CELERY_APP_NAME = "books.tasks.celery_app"

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
Instrumentator().instrument(app).expose(app) #to track web metrics (e.g. grafana)

DJANGO_URL = os.getenv("DJANGO_URL", "http://host.docker.internal:8000/api/books/")

@app.get("/books/")
async def list_books():
    async with httpx.AsyncClient(timeout=500.0) as client:
        r = await client.get(DJANGO_URL)
        try:
            data = r.json()
        except Exception:
            data = {"error": "Invalid JSON from Django", "content": r.text}
    return data


@app.get("/books/{book_id}/")
async def get_book(book_id: int):
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{DJANGO_URL}{book_id}/")
    if r.status_code == 404:
        raise HTTPException(status_code=404, detail="Book not found")
    return r.json()

async def create_book(
    title: str = Form(...),
    description: str = Form(""),
    author: int = Form(...),
    book_genre: str = Form("[]"),
    images: List[UploadFile] = File(None)
):
    try:
        genre_list = json.loads(book_genre)  # parse ["fiction", "fantasy"]
    except Exception:
        genre_list = []
    data = {"title": title, "description": description, "author": author, "book_genre": genre_list}
    
    if len(images) > 5:
        raise HTTPException(status_code=400, detail="You can upload a maximum of 5 images.")

    for img in images:
        contents = await img.read()
        if len(contents) > 5 * 1024 * 1024:
            raise HTTPException(status_code=400, detail=f"{img.filename} exceeds 5MB limit.")
        await img.seek(0)  # reset pointer so Django still receives file

    files = [("images", (img.filename, img.file, img.content_type)) for img in images]
    async with httpx.AsyncClient() as client:
        r = await client.post(f"{DJANGO_URL}", data=data, files=files)
        return r.json()

@app.put("/books/{book_id}/")
async def update_book(book_id: int, book: dict):
    async with httpx.AsyncClient() as client:
        r = await client.put(f"{DJANGO_URL}{book_id}/", json=book)
    return r.json()

@app.delete("/books/{book_id}/")
async def delete_book(book_id: int):
    async with httpx.AsyncClient() as client:
        r = await client.delete(f"{DJANGO_URL}{book_id}/")
    if r.status_code == 404:
        raise HTTPException(status_code=404, detail="Book not found")
    return {"status": "deleted"}

@app.post("/books/bulk_upload/")
async def bulk_upload_books(file: UploadFile = File(...)):
    current_directory = os.getcwd()
    # Save uploaded Excel file
    file_location = os.path.join(UPLOAD_DIR, file.filename)
    with open(file_location, "wb") as f:
        f.write(await file.read())

    # Trigger Celery task
    task = process_books_excel.delay(file_location)

    return {"task_id": task.id, "filename": file.filename}

@app.get("/tasks/{task_id}/status/")
async def get_status(task_id: str):
    from celery.result import AsyncResult
    task_result = AsyncResult(task_id)
    if task_result.state == "PROGRESS":
        return {"status": "PROGRESS", **task_result.info}
    elif task_result.state == "SUCCESS":
        return {"status": "COMPLETED", "result": task_result.result}
    else:
        return {"status": task_result.state}

@app.get("/books/progress/{task_id}")
async def get_progress(task_id: str):
    def event_stream():
        result = AsyncResult(task_id, app=CELERY_APP_NAME)
        while not result.ready():
            info = result.info or {"current": 0, "total": 1}
            yield f"data: {json.dumps(info)}\n\n"
            time.sleep(1)
        yield f"data: {json.dumps(result.info or {})}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")
