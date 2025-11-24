# Multi-stage Dockerfile for warmup-fix project
# Supports both development and testing environments

FROM python:3.11-slim AS base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    default-libmysqlclient-dev \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Copy requirements first for layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --upgrade pip && \
    pip install -r requirements.txt

# Copy project files
COPY . .

# Create necessary directories
RUN mkdir -p /app/logs

# Run migrations
RUN python manage.py migrate --noinput

# Expose port
EXPOSE 8000

# Default command runs tests
CMD ["bash", "test.sh"]

# Alternative: Run server
# CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
