import api from "./clients.js";
import notification from "/cdn/js/notification.js";

const SERVICE_TYPE_MAP = {
  Урок: "lesson",
  "Пробный урок": "trial",
  "Подготовка к ЕГЭ (курс)": "ege_course",
  "Подготовка к ОГЭ (курс)": "oge_course",
};

const DURATION_MAP = {
  "30 мин": 30,
  "60 мин": 60,
  "90 мин": 90,
};

// =========================================================
// Загрузка категорий с API
// =========================================================

async function loadCategories() {
  const container = document.getElementById("subjects-container");
  if (!container) return;

  try {
    const categories = await api.getCategories();

    if (typeof window.initSubjects === "function") {
      window.initSubjects(categories);
    }
  } catch (err) {
    console.error("Не удалось загрузить категории:", err);
    const container = document.getElementById("subjects-container");
    if (container) {
      container.innerHTML =
        "<span>Не удалось загрузить предметы. Обновите страницу.</span>";
    }
  }
}

// Запускаем сразу при загрузке модуля (DOM уже готов в SPA-контексте)
loadCategories();

// =========================================================
// Сборка данных формы
// =========================================================

function collectFormData() {
  const get = (name) => {
    const el = document.querySelector(`[name="${name}"]`);
    return el ? el.value.trim() : "";
  };

  const getRadio = (name) => {
    const el = document.querySelector(`input[name="${name}"]:checked`);
    return el ? el.value : "";
  };

  const payload = {
    last_name: get("last_name"),
    first_name: get("first_name"),
    patronymic: get("patronymic"),
    email: get("email"),
    phone: get("phone"),
    telegram: get("telegram"),
    experience: getRadio("experience"),
    status: getRadio("status"),
    education_place: get("education_place"),
    about_text: get("about_text"),
    password: get("password"),
    subjects: {},
  };

  // Предметы из глобального state (определён в table-tutor.js)
  if (typeof state !== "undefined") {
    for (const [subjectId, subjectData] of Object.entries(state)) {
      const services = [];

      for (const row of subjectData.rows) {
        const serviceType = SERVICE_TYPE_MAP[row.service];
        if (!serviceType) continue;

        const isCourse =
          row.service === "Подготовка к ЕГЭ (курс)" ||
          row.service === "Подготовка к ОГЭ (курс)";

        const serviceEntry = { service_type: serviceType };

        if (isCourse) {
          if (row.lessons)
            serviceEntry.lessons_count = parseInt(row.lessons, 10);
        } else {
          serviceEntry.duration_minutes = DURATION_MAP[row.duration] ?? 60;
        }

        serviceEntry.price =
          row.service === "Пробный урок" ? 0 : parseInt(row.price, 10) || 0;

        services.push(serviceEntry);
      }

      payload.subjects[subjectId] = {
        grades: Array.from(subjectData.grades),
        services,
      };
    }
  }

  return payload;
}

// =========================================================
// Валидация
// =========================================================

function validatePayload(payload) {
  const errors = [];
  if (!payload.last_name) errors.push("Укажите фамилию");
  if (!payload.first_name) errors.push("Укажите имя");
  if (!payload.email) errors.push("Укажите email");
  if (!payload.phone) errors.push("Укажите телефон");
  if (!payload.experience) errors.push("Выберите опыт преподавания");
  if (!payload.status) errors.push("Выберите статус");
  if (!payload.password) errors.push("Придумайте пароль");
  if (Object.keys(payload.subjects).length === 0)
    errors.push("Выберите хотя бы один предмет");
  return errors;
}

// =========================================================
// Регистрация
// =========================================================

async function registerTutor() {
  const payload = collectFormData();

  const errors = validatePayload(payload);
  if (errors.length > 0) {
    alert("Пожалуйста, исправьте ошибки:\n\n" + errors.join("\n"));
    return;
  }

  const btn = document.getElementById("register-btn");
  if (btn) {
    btn.disabled = true;
    btn.textContent = "Отправка...";
  }

  try {
    await api.tutorRegister(payload);
    notification("Анкета успешно создана!");
    window.location.href = "/auth/tutor";
  } catch (err) {
    console.error("Ошибка регистрации:", err);
    alert(
      err.message || "Не удалось подключиться к серверу. Проверьте соединение.",
    );
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML =
        '<i class="material-symbols-rounded">school</i> Создать анкету';
    }
  }
}

// =========================================================
// Вход
// =========================================================

async function handleLogin() {
  const email = document.getElementById("email").value;
  const password = document.getElementById("password").value;

  const button = document.querySelector("#auth-tutor button.accent");

  try {
    button.disabled = true;
    button.innerHTML =
      '<i class="material-symbols-rounded">hourglass_empty</i> Загрузка...';

    await api.login(email, password);

    notification("Вход выполнен!");
    window.location.href = "/profile";
  } catch (error) {
    console.error("Ошибка входа:", error);
    alert(error.message || "Произошла ошибка. Попробуйте снова.");
  } finally {
    button.disabled = false;
    button.innerHTML = '<i class="material-symbols-rounded">login</i> Войти';
  }
}

window.handleLogin = handleLogin;

// SPA-совместимое делегирование
document.addEventListener("click", (e) => {
  if (e.target.closest("#register-btn")) {
    e.preventDefault();
    registerTutor();
  }
});
