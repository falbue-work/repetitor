let URL = 'https://api.repetitor.my';
if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
    URL = 'http://localhost:8000';
    console.log('Используем локальный API:', URL);
}

const extractErrorMessage = (errorData) => {
    if (!errorData) return null;
    const { detail } = errorData;
    if (!detail) return null;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail)) {
        return detail.map((e) => e.msg || '').filter(Boolean).join('; ');
    }
    return null;
};

class FastApiUserClient {
    constructor(baseURL) {
        this.baseURL = baseURL;
        this.tokenKey = 'access_token';
    }

    getToken() { return localStorage.getItem(this.tokenKey); }
    setToken(token) { localStorage.setItem(this.tokenKey, token); }
    clearToken() { localStorage.removeItem(this.tokenKey); }
    isAuthenticated() { return !!this.getToken(); }

    async request(url, options = {}) {
        const headers = {
            'Content-Type': 'application/json',
            ...options.headers,
        };

        const token = this.getToken();
        if (token) headers['Authorization'] = `Bearer ${token}`;

        try {
            const response = await fetch(this.baseURL + url, { ...options, headers });

            if (response.status === 401) {
                this.clearToken();
                window.location.href = '/login';
                throw new Error('Сессия истекла. Войдите снова.');
            }

            if (response.status === 204) return null;

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                const message = extractErrorMessage(errorData) || `Ошибка HTTP: ${response.status}`;
                throw new Error(message);
            }

            return response.json();
        } catch (error) {
            if (error.name === 'TypeError' && error.message.includes('fetch')) {
                throw new Error('Ошибка сети. Проверьте подключение к интернету.');
            }
            throw error;
        }
    }

    get(url, options = {}) { return this.request(url, { ...options, method: 'GET' }); }
    delete(url, options = {}) { return this.request(url, { ...options, method: 'DELETE' }); }

    _mutate(url, method, body = null, options = {}) {
        return this.request(url, {
            ...options,
            method,
            body: body ? JSON.stringify(body) : null,
        });
    }

    post(url, body = null, options = {}) { return this._mutate(url, 'POST', body, options); }
    put(url, body = null, options = {}) { return this._mutate(url, 'PUT', body, options); }
    patch(url, body = null, options = {}) { return this._mutate(url, 'PATCH', body, options); }

    async login(email, password) {
        const formData = new URLSearchParams();
        formData.append('username', email);
        formData.append('password', password);

        const response = await fetch(this.baseURL + '/auth/jwt/login', {
            method: 'POST',
            headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
            body: formData.toString(),
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(extractErrorMessage(errorData) || 'Неверный логин или пароль');
        }

        const data = await response.json();
        this.setToken(data.access_token);
        return data;
    }

    async register(email, password, first_name) {
        const data = { email, password, first_name, "is_active": true, "is_superuser": false, "is_verified": false, "phone": "", role: "user" };
        const response = await this.post('/auth/register', data);
        await this.login(email, password);
        return response;
    }

    logout() {
        this.clearToken();
        window.location.href = '/login';
    }
}

const api = new FastApiUserClient(URL);
export default api;