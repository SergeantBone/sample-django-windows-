# celery_worker/worker.py

from celery import Celery

# Celery app instance
celery_app = Celery(
    "books_worker",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/1"
)

# if multiple task modules exist
celery_app.autodiscover_tasks(["books.tasks"])

if __name__ == "__main__":
    celery_app.start()
