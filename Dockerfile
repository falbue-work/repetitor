FROM python:3.14.3-slim

# Устанавливаем Nginx
RUN apt-get update && \
    apt-get install -y nginx && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Копируем requirements и устанавливаем зависимости
COPY app/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Копируем бекенд
COPY app/ ./app/

# Копируем фронтенд (статику)
COPY web/ /usr/share/nginx/html/

# Копируем конфигурацию Nginx для SPA
COPY nginx.conf /etc/nginx/sites-available/default

# Открываем порты
EXPOSE 2100 2103

# Запускаем Nginx в фоне и uvicorn
CMD nginx && uvicorn app.main:app --host 0.0.0.0 --port 2100