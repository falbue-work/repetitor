// Импортируем ваш API-клиент
import api from './api/clients.js';
import notification from '/cdn/js/notification.js';

const form = document.getElementById('auth-form');
const loginSection = document.getElementById('login');
const registerSection = document.getElementById('register');

// Авто-редирект, если пользователь уже авторизован
if (api.isAuthenticated()) {
    window.location.href = '/profile';
}

// Управление состоянием кнопки (спиннер)
function setLoading(button, isLoading, originalText) {
    button.disabled = isLoading;
    if (isLoading) {
        button.dataset.originalText = originalText;
        button.textContent = 'Загрузка...';
    } else {
        button.textContent = button.dataset.originalText || originalText;
    }
}

// Отправка формы
form.addEventListener('submit', async (e) => {
    e.preventDefault();

    const isLogin = !loginSection.hidden;
    const submitBtn = form.querySelector(`#${isLogin ? 'login' : 'register'} button[type="submit"]`);
    const originalText = submitBtn.textContent;

    try {
        if (isLogin) {
            await handleLogin(submitBtn, originalText);
        } else {
            await handleRegister(submitBtn, originalText);
        }
    } catch (error) {
        // Ошибки логируем и показываем через глобальную notification
        console.error('Auth error:', error);
        notification(error.message, 'error');
    } finally {
        setLoading(submitBtn, false, originalText);
    }
});

// Логика логина
async function handleLogin(button, originalText) {
    const email = document.getElementById('email').value.trim();
    const password = document.getElementById('password').value;

    if (!email || !password) {
        throw new Error('Заполните все поля');
    }

    setLoading(button, true, originalText);

    // Используем ваш метод login (он уже шлёт form-data для fastapi-users)
    await api.login(email, password);

    notification('Вход выполнен!', 'success');

    // Небольшая задержка, чтобы пользователь увидел уведомление
    setTimeout(() => {
        window.location.href = '/profile';
    }, 500);
}

// Логика регистрации
async function handleRegister(button, originalText) {
    const first_name = document.getElementById('reg-name').value.trim();
    const email = document.getElementById('reg-email').value.trim();
    const password = document.getElementById('reg-password').value;
    const passwordConfirm = document.getElementById('reg-password-confirm').value;

    if (!first_name || !email || !password) {
        throw new Error('Заполните все поля');
    }

    if (password !== passwordConfirm) {
        throw new Error('Пароли не совпадают');
    }

    if (password.length < 6) {
        throw new Error('Пароль должен быть не менее 6 символов');
    }

    setLoading(button, true, originalText);

    await api.register(email, password, first_name);

    notification('Регистрация прошла успешно!', 'success');

    setTimeout(() => {
        window.location.href = '/profile';
    }, 500);
}