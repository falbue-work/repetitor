const URL = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" ? "http://localhost:8000" : "https://api.repetitor.my";

const extractErrorMessage = (errorData) => {
    const detail = errorData?.detail;
    if (!detail) return null;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail)) {
        return detail
            .map((e) => e.msg)
            .filter(Boolean)
            .join("; ");
    }
    return null;
};

class FastApiUserClient {
    constructor(baseURL) {
        this.baseURL = baseURL;
        this.tokenKey = "access_token";
        this.userPrefix = "user_";
    }

    getToken() {
        return localStorage.getItem(this.tokenKey);
    }

    setToken(token) {
        localStorage.setItem(this.tokenKey, token);
    }

    clearToken() {
        localStorage.removeItem(this.tokenKey);
    }

    isAuthenticated() {
        return !!this.getToken();
    }

    saveUserData(userData) {
        if (!userData || typeof userData !== "object") return;
        Object.entries(userData).forEach(([key, value]) => {
            const storageKey = this.userPrefix + key;
            if (value === undefined || value === null) {
                localStorage.removeItem(storageKey);
                return;
            }
            const storedValue = typeof value === "string" ? value : JSON.stringify(value);
            localStorage.setItem(storageKey, storedValue);
        });
    }

    getUserData() {
        const userData = {};
        for (let i = 0; i < localStorage.length; i++) {
            const storageKey = localStorage.key(i);
            if (!storageKey || !storageKey.startsWith(this.userPrefix)) continue;
            const key = storageKey.slice(this.userPrefix.length);
            const rawValue = localStorage.getItem(storageKey);
            try {
                userData[key] = JSON.parse(rawValue);
            } catch {
                userData[key] = rawValue;
            }
        }
        return Object.keys(userData).length ? userData : null;
    }

    clearUserData() {
        const keysToRemove = [];
        for (let i = 0; i < localStorage.length; i++) {
            const storageKey = localStorage.key(i);
            if (storageKey && storageKey.startsWith(this.userPrefix)) {
                keysToRemove.push(storageKey);
            }
        }
        keysToRemove.forEach((key) => localStorage.removeItem(key));
    }

    logout() {
        this.clearToken();
        this.clearUserData();
        window.location.href = "/";
    }

    handleUnauthorized() {
        this.clearToken();
        this.clearUserData();
        if (window.location.pathname !== "/auth") {
            window.location.href = "/auth";
        }
    }

    async fetchCurrentUser() {
        const userData = await this.get("/users/me/full");
        this.saveUserData(userData);
        return userData;
    }

    async request(url, options = {}) {
        const headers = {
            "Content-Type": "application/json",
            ...options.headers,
        };
        const token = this.getToken();
        if (token) headers["Authorization"] = `Bearer ${token}`;

        let response;
        try {
            response = await fetch(this.baseURL + url, { ...options, headers });
        } catch {
            throw new Error("Ошибка сети. Проверьте подключение к интернету.");
        }

        if (response.status === 401 || response.status === 422) {
            this.handleUnauthorized();
            throw new Error("Сессия истекла. Пожалуйста, войдите снова.");
        }

        if (response.status === 204) return null;

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(extractErrorMessage(errorData) || `Ошибка HTTP: ${response.status}`);
        }

        return response.json();
    }

    get(url, options = {}) {
        return this.request(url, { ...options, method: "GET" });
    }

    delete(url, options = {}) {
        return this.request(url, { ...options, method: "DELETE" });
    }

    _mutate(url, method, body = null, options = {}) {
        return this.request(url, {
            ...options,
            method,
            body: body ? JSON.stringify(body) : null,
        });
    }

    post(url, body = null, options = {}) {
        return this._mutate(url, "POST", body, options);
    }

    put(url, body = null, options = {}) {
        return this._mutate(url, "PUT", body, options);
    }

    patch(url, body = null, options = {}) {
        return this._mutate(url, "PATCH", body, options);
    }

    async login(email, password) {
        const formData = new URLSearchParams({ username: email, password });

        const response = await fetch(this.baseURL + "/auth/jwt/login", {
            method: "POST",
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
            body: formData.toString(),
        });

        if (!response.ok) {
            const errorData = await response.json().catch(() => ({}));
            throw new Error(extractErrorMessage(errorData) || "Неверный логин или пароль");
        }

        const data = await response.json();
        this.setToken(data.access_token);
        await this.fetchCurrentUser();
        return data;
    }

    async register(email, password, first_name) {
        const payload = {
            email,
            password,
            first_name,
            is_active: true,
            is_superuser: false,
            is_verified: false,
            phone: "",
            role: "user",
        };
        const response = await this.post("/auth/register", payload);
        await this.login(email, password);
        return response;
    }

    async tutorRegister(payload) {
        const response = await this.post("/tutors/create", payload);
        return response;
    }
}

const api = new FastApiUserClient(URL);
export default api;
