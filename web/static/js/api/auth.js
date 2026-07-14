import api from "./clients.js";
import notification from "/cdn/js/notification.js";

const form = document.getElementById("auth-form");
const loginSection = document.getElementById("login");
const registerSection = document.getElementById("register");

const val = (id) => document.getElementById(id).value.trim();
const rawVal = (id) => document.getElementById(id).value;

function setLoading(button, isLoading) {
    if (isLoading) {
        button.dataset.originalText ??= button.textContent;
        button.disabled = true;
        button.textContent = "Загрузка...";
    } else {
        button.disabled = false;
        button.textContent = button.dataset.originalText ?? button.textContent;
    }
}

async function redirectIfAlreadyAuthenticated() {
    if (!api.isAuthenticated()) return;

    try {
        await api.fetchCurrentUser();
        window.location.href = "/profile";
    } catch {}
}

redirectIfAlreadyAuthenticated();

form.addEventListener("submit", async (e) => {
    e.preventDefault();

    const isLogin = !loginSection.hidden;
    const submitBtn = form.querySelector(`#${isLogin ? "login" : "register"} button[type="submit"]`);

    try {
        await (isLogin ? handleLogin(submitBtn) : handleRegister(submitBtn));
    } catch (error) {
        console.error("Auth error:", error);
        notification(error.message, "error");
    } finally {
        setLoading(submitBtn, false);
    }
});

async function handleLogin(button) {
    const email = val("email");
    const password = rawVal("password");

    if (!email || !password) {
        throw new Error("Заполните все поля");
    }

    setLoading(button, true);
    await api.login(email, password);
    notification("Вход выполнен!");
    window.location.href = "/profile";
}

async function handleRegister(button) {
    const first_name = val("reg-name");
    const email = val("reg-email");
    const password = rawVal("reg-password");
    const passwordConfirm = rawVal("reg-password-confirm");

    if (!first_name || !email || !password) {
        throw new Error("Заполните все поля");
    }
    if (password !== passwordConfirm) {
        throw new Error("Пароли не совпадают");
    }
    if (password.length < 6) {
        throw new Error("Пароль должен быть не менее 6 символов");
    }

    setLoading(button, true);
    await api.register(email, password, first_name);
    notification("Регистрация прошла успешно!", "success");
}
