FROM python:3.14.3-slim

RUN apt-get update && \
    apt-get install -y nginx && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

COPY web/ /usr/share/nginx/html/

COPY nginx.conf /etc/nginx/sites-available/default

EXPOSE 2100 2103

CMD ["sh", "-c", "nginx && uvicorn app.main:app --host 0.0.0.0 --port 2100"]