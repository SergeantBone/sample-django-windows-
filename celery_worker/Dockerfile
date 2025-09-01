FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system deps for excel + python libs
RUN apt-get update && apt-get install -y \
    gcc \
    python3-dev \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY celery_worker/requirements.txt /app/requirements.txt


RUN pip install --no-cache-dir -r requirements.txt


COPY book_service /app/book_service
COPY celery_worker /app/celery_worker

CMD ["celery", "-A", "book_service.books.tasks.celery_app", "worker", "--loglevel=INFO"]
