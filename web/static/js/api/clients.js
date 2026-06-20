class FastApiUserClient {
    constructor(baseURL) {
        this.baseURL = baseURL;
        this.tokenKey = 'access_token';
    }

    // Получение токена
    getToken() {
        return localStorage.getItem(this.tokenKey);
    }

    // Сохранение токена
    setToken(token) {
        localStorage.setItem(this.tokenKey, token);
    }

    // Очистка токена
    clearToken() {
        localStorage.removeItem(this.tokenKey);
    }

    // Проверка авторизации
    isAuthenticated() {
        return !!this.getToken();
    }

    // Базовый метод для всех запросов
    async request(url, options = {}) {
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        // Добавляем токен, если он есть
        const token = this.getToken();
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }

        try {
            const response = await fetch(this.baseURL + url, {
                ...options,
                headers,
            });

            // Обработка 401 - токен истек или невалиден
            if (response.status === 401) {
                this.clearToken();
                window.location.href = '/login';
                throw new Error('Сессия истекла. Войдите снова.');
            }

            // Обработка остальных ошибок
            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.detail || `Ошибка HTTP: ${response.status}`);
            }

            // Если ответ пустой (например, 204 No Content)
            if (response.status === 204) {
                return null;
            }

            return response.json();

        } catch (error) {
            // Сетевые ошибки
            if (error.name === 'TypeError' && error.message.includes('fetch')) {
                throw new Error('Ошибка сети. Проверьте подключение к интернету.');
            }
            throw error;
        }
    }

    // Удобные методы для разных типов запросов

    get(url, options = {}) {
        return this.request(url, { ...options, method: 'GET' });
    }

    post(url, body = null, options = {}) {
        return this.request(url, {
            ...options,
            method: 'POST',
            body: body ? JSON.stringify(body) : null,
        });
    }

    put(url, body = null, options = {}) {
        return this.request(url, {
            ...options,
            method: 'PUT',
            body: body ? JSON.stringify(body) : null,
        });
    }

    patch(url, body = null, options = {}) {
        return this.request(url, {
            ...options,
            method: 'PATCH',
            body: body ? JSON.stringify(body) : null,
        });
    }

    delete(url, options = {}) {
        return this.request(url, { ...options, method: 'DELETE' });
    }

    // Специальный метод для логина через fastapi-users
    async login(email, password) {
        // fastapi-users ожидает form-data, а не JSON
        const formData = new URLSearchParams();
        formData.append('username', email); // fastapi-users по умолчанию ждет 'username'
        formData.append('password', password);

        const response = await fetch(this.baseURL + '/auth/jwt/login', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
            },
            body: formData.toString(),
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(errorData.detail || 'Неверный логин или пароль');
        }

        const data = await response.json();
        this.setToken(data.access_token);
        return data;
    }

    // Метод для регистрации (если нужна)
    async register(email, password) {
        return this.post('/auth/register', {
            email,
            password,
        });
    }

    // Метод для выхода (просто очищаем токен)
    logout() {
        this.clearToken();
        window.location.href = '/login';
    }
}

// Создаем и экспортируем экземпляр
const api = new FastApiUserClient('https://api.repetitor.my');
export default api;