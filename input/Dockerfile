FROM python:3.11-slim
WORKDIR /app
COPY . /app

RUN pip install --upgrade pip && \
    if [ -f requirements.txt ]; then pip install -r requirements.txt; fi

RUN python manage.py migrate || true

CMD ["/bin/bash", "./scripts/test.sh"]
