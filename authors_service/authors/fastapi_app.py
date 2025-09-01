from fastapi import FastAPI, HTTPException
import httpx
import os
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

app = FastAPI(title="Authors Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
Instrumentator().instrument(app).expose(app) #to track web metrics (e.g. grafana)

DJANGO_URL = os.getenv("DJANGO_URL", "http://host.docker.internal:8000/api/authors/")  # host Django


@app.get("/authors/")
async def list_authors():
    async with httpx.AsyncClient() as client:
        r = await client.get(DJANGO_URL)
    return r.json()

@app.get("/authors/{author_id}/")
async def get_author(author_id: int):
    async with httpx.AsyncClient() as client:
        r = await client.get(f"{DJANGO_URL}{author_id}/")
    if r.status_code == 404:
        raise HTTPException(status_code=404, detail="Author not found")
    return r.json()

@app.post("/authors/")
async def create_author(author: dict):
    async with httpx.AsyncClient() as client:
        r = await client.post(DJANGO_URL, json=author)
    return r.json()

@app.put("/authors/{author_id}/")
async def update_author(author_id: int, author: dict):
    async with httpx.AsyncClient() as client:
        r = await client.put(f"{DJANGO_URL}{author_id}/", json=author)
    return r.json()

@app.delete("/authors/{author_id}/")
async def delete_author(author_id: int):
    async with httpx.AsyncClient() as client:
        r = await client.delete(f"{DJANGO_URL}{author_id}/")
    if r.status_code == 404:
        raise HTTPException(status_code=404, detail="Author not found")
    return {"status": "deleted"}

