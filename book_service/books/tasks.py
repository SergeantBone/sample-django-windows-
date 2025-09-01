from celery import Celery, shared_task, current_task
import time
import openpyxl
import os
import httpx

celery_app = Celery(
    "books_worker",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/1"
)
DJANGO_BOOKS_URL = "http://host.docker.internal:8000/api/books/"


@shared_task(bind=True, name="books.tasks.process_books_excel")
def process_books_excel(self, file_path):
    """
    Processes an Excel file by calling Django's API.
    """
    current_directory = os.getcwd()
    UPLOAD_DIR = file_path
    wb = openpyxl.load_workbook(UPLOAD_DIR)
    ws = wb.active
    total = ws.max_row - 1
    processed = 0

    with httpx.Client(timeout=10.0) as client:
        for row in ws.iter_rows(min_row=2, values_only=True):
            title, description, author_id = row[:3]
            payload = {
                "title": title,
                "description": description,
                "author": author_id,
                "book_genre": []
            }

            try:
                resp = client.post(DJANGO_BOOKS_URL, data=payload)
                resp.raise_for_status()
            except Exception as e:
                continue

            processed += 1
            self.update_state(
                state="PROGRESS",
                meta={"current": processed, "total": total}
            )
            time.sleep(0.1)

    return {"status": "COMPLETED", "current": processed, "total": total}