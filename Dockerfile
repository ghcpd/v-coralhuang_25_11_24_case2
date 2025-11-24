FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1
WORKDIR /app

COPY . /app

RUN apt-get update && \
    apt-get install -y --no-install-recommends bash curl && \
    rm -rf /var/lib/apt/lists/*

RUN chmod +x /app/setup.sh /app/test.sh /app/run.sh || true

RUN /bin/bash /app/setup.sh

CMD ["/bin/bash", "/app/test.sh"]
