import api from "./api/clients.js";
import notification from "/cdn/js/notification.js";
import { spa } from "/cdn/js/utils/spa.js";

const URL = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" ? "http://localhost:8000" : "https://api.repetitor.my";

const urlPath = window.location.pathname;
const tutorId = urlPath.split("/").pop();

// Map status values
const statusMap = {
  school_teacher: "Школьный учитель",
  university_teacher: "Преподаватель вуза",
  self_employed: "Самозанятый",
  individual_entrepreneur: "ИП",
  student: "Студент",
  graduate: "Выпускник",
};

// Map experience values
const experienceMap = {
  no_experience: "Нет опыта",
  less_than_year: "Меньше года",
  one_three_years: "1-3 года",
  three_five_years: "3-5 лет",
  five_ten_years: "5-10 лет",
  more_than_ten_years: "Более 10 лет",
};

// Fetch data
async function loadTutorData() {
  try {
    const data = await api.get(`/tutors/${tutorId}`);

    // Fill basic info
    const { user } = data;
    document.getElementById("FIO").textContent = `${user.last_name} ${user.first_name} ${user.patronymic}`;

    // Specialization from first subject
    if (data.subjects && data.subjects.length > 0) {
      document.getElementById("specialization").textContent = `Репетитор по ${data.subjects[0].category_name.toLowerCase()}`;
    }

    document.getElementById("description").textContent = data.about_text;
    document.getElementById("phone").innerHTML = `<b>${user.phone}</b>`;
    document.getElementById("telegram").innerHTML = `<b>@${user.telegram_username}</b>`;
    document.getElementById("status").innerHTML = `<b>${statusMap[data.status] || data.status}</b>`;
    document.getElementById("experience").innerHTML = `<b>${experienceMap[data.experience] || data.experience}</b>`;

    // Render media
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

    // Render price list
    const priceSection = document.querySelector("article:nth-child(3) section");
    if (data.subjects && data.subjects.length > 0) {
      data.subjects.forEach((subject) => {
        if (subject.services && subject.services.length > 0) {
          subject.services.forEach((service) => {
            const serviceItem = document.createElement("div");

            let serviceName = "";
            let duration = "";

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
  } catch (error) {
    console.error("Error loading tutor data:", error);
  }
}

spa(loadTutorData);
