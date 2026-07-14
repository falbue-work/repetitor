import api from "./api/clients.js";
import notification from "/cdn/js/notification.js";
import { spa } from "/cdn/js/utils/spa.js";

const URL = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" ? "http://localhost:8000" : "https://api.repetitor.my";

const urlPath = window.location.pathname;
const tutorId = urlPath.split("/").pop();

const statusMap = {
  school_teacher: "Школьный учитель",
  university_teacher: "Преподаватель вуза",
  self_employed: "Самозанятый",
  individual_entrepreneur: "ИП",
  student: "Студент",
  graduate: "Выпускник",
};

const experienceMap = {
  no_experience: "Нет опыта",
  less_than_year: "Меньше года",
  one_three_years: "1-3 года",
  three_five_years: "3-5 лет",
  five_ten_years: "5-10 лет",
  more_than_ten_years: "Более 10 лет",
};

// ==========================================
// 1. ПЕРЕМЕННЫЕ ДЛЯ РАСПИСАНИЯ (ЗАПОЛНЯТСЯ ИЗ API)
// ==========================================
let PRICES = {};
let LESSON_TYPES = [];
let bookedSlots = new Set();

async function loadTutorData() {
  try {
    const data = await api.get(`/tutors/${tutorId}`);
    const { user } = data;

    // --- Заполнение профиля репетитора (ваш код) ---
    document.getElementById("FIO").textContent = `${user.last_name} ${user.first_name} ${user.patronymic}`;
    if (data.subjects && data.subjects.length > 0) {
      document.getElementById("specialization").textContent = `Репетитор по ${data.subjects[0].category_name.toLowerCase()}`;
    }
    document.getElementById("description").textContent = data.about_text;
    document.getElementById("phone").innerHTML = `<b>${user.phone}</b>`;
    document.getElementById("telegram").innerHTML = `<b>@${user.telegram_username}</b>`;
    document.getElementById("status").innerHTML = `<b>${statusMap[data.status] || data.status}</b>`;
    document.getElementById("experience").innerHTML = `<b>${experienceMap[data.experience] || data.experience}</b>`;

    const mediaSection = document.getElementById("media");
    if (data.media && data.media.length > 0) {
      data.media.forEach((item) => {
        const mediaItem = document.createElement("div");
        mediaItem.innerHTML = `
          <img src="${URL}${item.url}" alt="${item.title}" />
          <p>${item.title}</p>
          <span>❤️ ${item.likes_count}</span>
        `;
        mediaSection.appendChild(mediaItem);
      });
    }

    const priceSection = document.querySelector("article:nth-child(3) section");
    if (data.subjects && data.subjects.length > 0) {
      data.subjects.forEach((subject) => {
        if (subject.services && subject.services.length > 0) {
          subject.services.forEach((service) => {
            const serviceItem = document.createElement("div");
            let serviceName = "",
              duration = "";

            if (service.service_type === "trial") {
              serviceName = `Пробный урок ${service.duration_minutes} мин (${subject.category_name})`;
              duration = `${service.duration_minutes} мин`;
            } else if (service.service_type === "lesson") {
              serviceName = `Урок ${service.duration_minutes} мин (${subject.category_name})`;
              duration = `${service.duration_minutes} мин`;
            } else if (service.service_type === "ege_course") {
              serviceName = `Курс ЕГЭ (${service.lessons_count} занятий)`;
              duration = `${service.lessons_count} занятий`;
            }

            const priceText = service.price === 0 ? "Бесплатно" : `${service.price} ₽`;
            serviceItem.innerHTML = `
              <div class="service-row">
                <span class="service-name">${serviceName}</span>
                <span class="service-duration">${duration}</span>
                <span class="service-price">${priceText}</span>
              </div>
            `;
            priceSection.appendChild(serviceItem);
          });
        }
      });
    }

    // --- ИНИЦИАЛИЗАЦИЯ РАСПИСАНИЯ НА ОСНОВЕ API ---
    initScheduleFromAPI(data);
    initializeSchedule();
  } catch (error) {
    console.error("Error loading tutor data:", error);
  }
}

// Адаптация данных из API для скрипта расписания
function initScheduleFromAPI(data) {
  const services = data.subjects[0]?.services || [];

  // 1. Динамически формируем цены и типы занятий
  services.forEach((service) => {
    if (service.service_type === "trial") {
      PRICES["free"] = service.price;
      LESSON_TYPES.push({ value: "free", label: "Пробное", duration: service.duration_minutes, slots: 1 });
    } else if (service.service_type === "lesson") {
      const key = service.duration_minutes.toString();
      PRICES[key] = service.price;
      LESSON_TYPES.push({ value: key, label: `${service.duration_minutes} мин`, duration: service.duration_minutes, slots: service.duration_minutes / 30 });
    }
  });

  // 2. Получаем занятые слоты (если бэкенд их отдаст в schedules)
  const schedules = data.subjects[0]?.schedules || [];
  if (schedules.length > 0) {
    // Раскомментируйте, когда бэкенд начнёт отдавать реальные занятые слоты
    // bookedSlots = new Set(schedules.map(s => `${s.day_of_week}-${s.start_hour}`));
  } else {
    // Временный fallback на mock-данные для демонстрации
    bookedSlots = new Set(["2-17", "2-18", "3-11", "3-12", "4-13", "4-14", "5-20", "6-16", "6-17"]);
  }

  // 3. Перерисовываем радио-кнопки в HTML под реальные услуги
  renderLessonTypes();
}

function renderLessonTypes() {
  const filterType = document.getElementById("filter-type");
  if (!filterType) return;
  filterType.innerHTML = "";

  LESSON_TYPES.forEach((type, index) => {
    const label = document.createElement("label");
    label.innerHTML = `
      <input type="radio" name="lesson" value="${type.value}" ${index === 0 ? "checked" : ""} />
      <span>
        <h5>${type.label}</h5>
        <h6>${type.slots} ${type.slots === 1 ? "ячейка" : "ячейки"}</h6>
      </span>
    `;
    filterType.appendChild(label);
  });
}

// ==========================================
// 2. ИСПРАВЛЕННЫЙ СКРИПТ РАСПИСАНИЯ
// ==========================================
const DAYS = ["ПН", "ВТ", "СР", "ЧТ", "ПТ", "СБ", "ВС"];
let state = { currentWeek: "current", lessonType: "free", selectedRanges: [] };
let currentWeekDates = [];

// Mock доступных слотов (заменится на логику из API, когда бэкенд будет их отдавать)
const availableSlots = new Set([
  "0-16",
  "0-17",
  "0-18",
  "0-19",
  "0-20",
  "1-17",
  "1-18",
  "1-19",
  "1-20",
  "2-16",
  "2-19",
  "2-20",
  "3-13",
  "3-14",
  "3-15",
  "3-16",
  "3-17",
  "3-18",
  "3-19",
  "3-20",
  "4-12",
  "4-15",
  "4-16",
  "4-17",
  "4-18",
  "4-19",
  "4-20",
  "5-14",
  "5-15",
  "5-16",
  "5-18",
  "5-19",
  "5-20",
  "5-21",
  "6-16",
  "6-18",
  "6-19",
  "6-20",
]);

function initializeSchedule() {
  currentWeekDates = getWeekDates();
  initializeEventListeners();
  updateWeekInfo();
  renderSchedule();
}

function initializeEventListeners() {
  document.querySelectorAll('input[name="lesson"]').forEach((radio) => {
    radio.addEventListener("change", (e) => {
      state.lessonType = e.target.value;
      state.selectedRanges = []; // Очищаем выбранные занятия при смене типа
      updateSummary();
      renderSchedule();
    });
  });

  document.querySelectorAll("nav button[data-week]").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      document.querySelectorAll("nav button[data-week]").forEach((b) => b.classList.remove("active"));
      e.currentTarget.classList.add("active");
      state.currentWeek = e.currentTarget.dataset.week;
      state.selectedRanges = []; // Очищаем выбранные занятия при смене недели
      updateSummary();
      renderSchedule();
      updateWeekInfo();
    });
  });

  document.getElementById("bookButton").addEventListener("click", () => {
    if (state.selectedRanges.length > 0) {
      document.getElementById("bookingModal").hidden = false;
    }
  });

  document.getElementById("closeModal").addEventListener("click", () => {
    document.getElementById("bookingModal").hidden = true;
  });

  document.getElementById("bookingModal").addEventListener("click", (e) => {
    if (e.target.id === "bookingModal") document.getElementById("bookingModal").hidden = true;
  });

  document.getElementById("urgency").addEventListener("input", (e) => {
    document.getElementById("urgencyValue").textContent = e.target.value + "/10";
  });

  document.getElementById("bookingForm").addEventListener("submit", handleFormSubmit);
}

function getWeekDates() {
  const today = new Date();
  const day = today.getDay();
  const diffToMonday = day === 0 ? -6 : 1 - day;

  const startOfCurrentWeek = new Date(today);
  startOfCurrentWeek.setDate(today.getDate() + diffToMonday);
  startOfCurrentWeek.setHours(0, 0, 0, 0);

  const startDate = new Date(startOfCurrentWeek);
  if (state.currentWeek === "next") startDate.setDate(startDate.getDate() + 7);

  const dates = [];
  for (let i = 0; i < 7; i++) {
    const date = new Date(startDate);
    date.setDate(startDate.getDate() + i);
    dates.push(date);
  }
  return dates;
}

function updateWeekInfo() {
  currentWeekDates = getWeekDates();
  document.getElementById("weekInfo").textContent = `${formatDate(currentWeekDates[0])} - ${formatDate(currentWeekDates[6])}`;
}

function formatDate(date) {
  const day = String(date.getDate()).padStart(2, "0");
  const month = String(date.getMonth() + 1).padStart(2, "0");
  const year = String(date.getFullYear()).slice(-2);
  return `${day}.${month}.${year}`;
}

function renderSchedule() {
  const grid = document.getElementById("scheduleGrid");
  grid.innerHTML = "";
  const grid_header = createElement("div", "grid-header", "");
  const weekday = createElement("div", "weekday", "");
  const dates = currentWeekDates;

  grid_header.appendChild(createElement("div", "first", ""));
  const header_slots = createElement("div", "header-slots", "");
  for (let hour = 8; hour <= 23; hour++) {
    const header_slot = createElement("div", "time-header", `${String(hour).padStart(2, "0")}⁰⁰`);
    header_slots.appendChild(header_slot);
  }
  grid_header.appendChild(header_slots);
  grid.appendChild(grid_header);

  dates.forEach((date, dayIndex) => {
    const weekday_data = createElement("div", "day-label");
    const day_data = createElement("div", "day-data");
    const day_body = createElement("div", "day-body");
    day_data.appendChild(createElement("div", "day-name", DAYS[dayIndex]));
    day_data.appendChild(createElement("div", "day-date", formatDate(date)));
    weekday_data.appendChild(day_data);
    weekday_data.appendChild(day_body);
    for (let hour = 0; hour <= (23 - 8) * 2; hour++) {
      const slotKey = `${dayIndex}-${hour}`;
      const slot = createElement("div", "time-slot");
      const status = getSlotStatus(slotKey);
      slot.classList.add(status);

      slot.dataset.key = slotKey;
      slot.dataset.day = dayIndex;
      slot.dataset.hour = hour;
      slot.dataset.date = date.toISOString().split("T")[0];
      slot.addEventListener("click", () => selectSlot(slotKey, slot, date, hour));
      day_body.appendChild(slot);
    }
    grid.appendChild(weekday_data);
  });
}

function getRequiredSlots() {
  const type = LESSON_TYPES.find((t) => t.value === state.lessonType);
  return type ? type.slots : 1;
}

// ИСПРАВЛЕНО: Проверка, занята ли ячейка в одном из выбранных диапазонов
function isSlotSelected(slotKey) {
  return state.selectedRanges.some((range) => range.includes(slotKey));
}

// ИСПРАВЛЕНО: Проверка, можно ли начать НОВЫЙ диапазон с этой ячейки
// Теперь учитываем, что ячейки не должны пересекаться с уже выбранными
function canStartNewRange(startSlotKey) {
  const requiredCount = getRequiredSlots();
  const [day, startHour] = startSlotKey.split("-").map(Number);
  for (let i = 0; i < requiredCount; i++) {
    const checkHour = startHour + i;
    if (checkHour > 23) return false;
    const slotKey = `${day}-${checkHour}`;
    if (bookedSlots.has(slotKey) || !availableSlots.has(slotKey) || isSlotSelected(slotKey)) return false;
  }
  return true;
}

function getSlotStatus(slotKey) {
  if (bookedSlots.has(slotKey)) return "booked";
  if (isSlotSelected(slotKey)) return "selected";
  if (!availableSlots.has(slotKey)) return "unavailable";
  if (!canStartNewRange(slotKey)) return "unavailable"; // Блокируем ячейки, с которых нельзя начать новое занятие
  return "available";
}

// ИСПРАВЛЕНО: Теперь добавляем/удаляем диапазоны, а не просто перезаписываем
function selectSlot(slotKey, slotElement, date, hour) {
  if (slotElement.classList.contains("booked") || slotElement.classList.contains("unavailable")) return;

  // Проверяем, не входит ли ячейка в уже выбранные диапазоны
  const existingRangeIndex = state.selectedRanges.findIndex((range) => range.includes(slotKey));

  if (existingRangeIndex !== -1) {
    // Отменяем выбор этого диапазона
    state.selectedRanges.splice(existingRangeIndex, 1);
  } else {
    // Добавляем новый диапазон
    const requiredSlots = getRequiredSlots();
    const [day, startHour] = slotKey.split("-").map(Number);
    const newRange = [];
    for (let i = 0; i < requiredSlots; i++) {
      newRange.push(`${day}-${startHour + i}`);
    }
    state.selectedRanges.push(newRange);
  }

  updateSummary();
  renderSchedule();
}

function updateSummary() {
  const bookButton = document.getElementById("bookButton");
  const summary = document.getElementById("summary");

  if (state.selectedRanges.length === 0) {
    summary.style.display = "none";
    bookButton.disabled = true;
    document.getElementById("selectedInfo").classList.remove("show");
    return;
  }

  const totalSlots = state.selectedRanges.reduce((sum, range) => sum + range.length, 0);
  const totalLessons = state.selectedRanges.length;
  const type = LESSON_TYPES.find((t) => t.value === state.lessonType);
  const duration = type ? type.duration : 30;
  const price = PRICES[state.lessonType] || 0;
  const totalPrice = price * totalLessons;

  document.getElementById("summaryTitle").textContent = type ? type.label : "Занятие";
  document.getElementById("summaryDetails").innerHTML =
    `<strong>${totalLessons} ${totalLessons === 1 ? "занятие" : totalLessons < 5 ? "занятия" : "занятий"}</strong> по ${duration} мин`;

  document.getElementById("summaryPrice").textContent = totalPrice > 0 ? `${totalPrice} ₽` : "Бесплатно";

  summary.style.display = "flex";
  bookButton.disabled = false;
}

async function handleFormSubmit(e) {
  e.preventDefault();
  const name = document.getElementById("name").value.trim();
  const phone = document.getElementById("phone").value.trim();

  if (!name) return showError("Пожалуйста, введите имя");
  if (!phone || phone.length < 10) return showError("Введите корректный номер телефона");

  const bookingData = buildBookingJSON();

  try {
    // Отправляем каждое бронирование отдельно, чтобы бэкенд корректно обработал
    for (const booking of bookingData.bookings) {
      if (typeof api.post === "function") {
        await api.post("/bookings", { booking });
      } else {
        await fetch(`${URL}/bookings`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ booking }),
        });
      }
    }

    showSuccess("Бронирование успешно отправлено!");

    setTimeout(() => {
      document.getElementById("bookingModal").hidden = true;
      document.getElementById("bookingForm").reset();
      state.selectedRanges = [];
      state.lessonType = LESSON_TYPES[0]?.value || "free";

      const firstRadio = document.querySelector(`input[name="lesson"][value="${state.lessonType}"]`);
      if (firstRadio) firstRadio.checked = true;

      updateSummary();
      renderSchedule();
    }, 2000);
  } catch (error) {
    showError("Ошибка при бронировании. Попробуйте позже.");
    console.error(error);
  }
}

// ИСПРАВЛЕНО: Теперь возвращаем массив бронирований
function buildBookingJSON() {
  const bookings = state.selectedRanges.map((range) => {
    const [day, startHour] = range[0].split("-").map(Number);
    const type = LESSON_TYPES.find((t) => t.value === state.lessonType);
    const duration = type ? type.duration : 30;
    const endHour = startHour + range.length;
    const dateStr = currentWeekDates[day].toISOString().split("T")[0];

    return {
      id: "BOOK_" + Date.now() + Math.random().toString(36).substr(2, 9),
      timestamp: new Date().toISOString(),
      tutor_id: parseInt(tutorId),
      customer: {
        name: document.getElementById("name").value,
        phone: document.getElementById("phone").value,
        email: document.getElementById("email").value || null,
      },
      lesson: {
        type: state.lessonType === "free" ? "trial" : "lesson",
        duration_minutes: duration,
        price_rub: PRICES[state.lessonType] || 0,
        urgency_level: parseInt(document.getElementById("urgency").value),
      },
      schedule: {
        date: dateStr,
        start_time: `${String(startHour).padStart(2, "0")}:00`,
        end_time: `${String(endHour).padStart(2, "0")}:00`,
        day_of_week: DAYS[day],
      },
      selected_slots: range,
    };
  });

  return { bookings };
}

function showError(message) {
  const errorDiv = document.getElementById("errorMessage");
  errorDiv.textContent = message;
  errorDiv.classList.add("show");
  setTimeout(() => errorDiv.classList.remove("show"), 4000);
}

function showSuccess(message) {
  const successDiv = document.getElementById("successMessage");
  successDiv.textContent = message;
  successDiv.classList.add("show");
}

function createElement(tag, className, content) {
  const el = document.createElement(tag);
  if (className) el.className = className;
  if (content) el.textContent = content;
  return el;
}

spa(loadTutorData);
