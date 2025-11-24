FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmysqlclient21 \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY . /app/

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Ensure manage.py is executable
RUN chmod +x manage.py

# Create database directory
RUN mkdir -p /app/data

# Run migrations
RUN python manage.py migrate --noinput || true

# Default command runs tests
CMD ["python", "-m", "pytest", "tests/", "-v", "--tb=short"]
