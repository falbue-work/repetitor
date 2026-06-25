import api from "./api/clients.js";
import notification from "/cdn/js/notification.js";
import { spa } from "/cdn/js/utils/spa.js";

function renderTutorCard(tutor) {
    const experienceMap = {
        less_than_year: "Меньше года",
        one_three_years: "1–3 года",
        three_to_five: "3–5 лет",
        more_than_five: "Более 5 лет",
    };

    const statusMap = {
        student: "Студент",
        graduate: "Выпускник",
        teacher: "Преподаватель",
        school_teacher: "Школьный учитель",
    };

    return `
    <article>
      <header>
      <nav>
        <figure>
          <img src="${tutor.avatar_url}" alt="Аватар ${tutor.user_id}">
          ${tutor.is_online ? '<span title="Онлайн"></span>' : ""}
        </figure>

        <div>
          <h3>${tutor.user.last_name} ${tutor.user.first_name}  ${tutor.user.patronymic || ""}</h3>
          <p>Опыт: ${experienceMap[tutor.experience] || tutor.experience}</p>
          <p>Статус: ${statusMap[tutor.status] || tutor.status}</p>
          <p>Место учёбы: ${tutor.education_place}</p>
          <p>Город ID: ${tutor.city_id}</p>
          <meter min="0" max="5" value="${tutor.rating}">${tutor.rating}/5</meter>
        </div>
        </nav>
        <button type="button">Подробнее</button>
      </header>

      <section>
        <h3>О себе</h3>
        <p>${tutor.about_text}</p>
      </section>

      <footer>
        <button type="button">Написать</button>
      </footer>
    </article>
  `;
}

async function getTutors() {
    const container = document.getElementById("tutors-list");

    try {
        const tutors = await api.get("/tutors");
        if (!tutors) {
            throw new Error("Нет данных");
        }
        container.innerHTML = tutors.map(renderTutorCard).join("");
    } catch (error) {
        console.error(error);
        notification(error.message || "Не удалось загрузить список репетиторов", "error");
    }
}

spa(getTutors);
