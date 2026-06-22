FROM python:3.14.3-slim

# Устанавливаем Nginx и git
RUN apt-get update && \
    apt-get install -y nginx git && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Копируем .gitconfig и инициализируем сабмодули
COPY .gitmodules ./
RUN git submodule init && \
    git submodule update

# Копируем requirements и устанавливаем зависимости
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Копируем бекенд
COPY app/ ./app/

# Копируем фронтенд (статику) включая сабмодули
COPY web/ /usr/share/nginx/html/

# Копируем конфигурацию Nginx для SPA
COPY nginx.conf /etc/nginx/sites-available/default

# Открываем порты
EXPOSE 2100 2103

# Запускаем Nginx в фоне и uvicorn
CMD nginx && uvicorn app.main:app --host 0.0.0.0 --port 2100