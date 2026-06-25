import api from "./api/clients.js";
import notification from "/cdn/js/notification.js";
import { spa } from "/cdn/js/utils/spa.js";

const experienceMap = {
  less_than_year: "Меньше года",
  one_three_years: "1–3 года",
  three_five_years: "3–5 лет",
  five_ten_years: "5–10 лет",
  ten_plus_years: "Более 10 лет",
};

function renderStars(rating) {
  const full = Math.min(5, Math.max(0, Math.round(rating)));
  return "★".repeat(full) + "☆".repeat(5 - full);
}

function renderTutorCard(tutor) {
  const firstName = tutor.user?.first_name || "";
  const lastName = tutor.user?.last_name || "";
  const patronymic = tutor.user?.patronymic || "";
  const fullName = [lastName, firstName, patronymic].filter(Boolean).join(" ");

  const avatarUrl =
    tutor.avatar_url ||
    `https://ui-avatars.com/api/?name=${encodeURIComponent(firstName + "+" + lastName)}&background=b9f8cf&color=00a63e&size=64&bold=true`;

  const subjects = (tutor.subjects || [])
    .slice(0, 3)
    .map((s) => `<span>${s.category_name}</span>`)
    .join("");

  const mediaItems = (tutor.media || []).slice(0, 8);
  const mediaSection =
    mediaItems.length > 0
      ? `
      <section>
        <header>
          <h6>ПРИМЕРЫ РАБОТ</h6>
          <span>⭐ ТОП</span>
        </header>
        <div>
          ${mediaItems
            .map(
              (m) => `
            <figure>
              <img src="${m.url}" alt="${m.title}" loading="lazy">
              ${m.type === "video" ? '<i class="material-symbols-rounded">play_circle</i>' : ""}
              <span><i class="material-symbols-rounded">thumb_up</i>${m.likes_count ?? 0}</span>
              <figcaption>
                <h6>${m.title}</h6>
              </figcaption>
            </figure>
          `,
            )
            .join("")}
        </div>
      </section>`
      : "";

  return `
    <article>
      <header>
        <nav>
          <figure>
            <img src="${avatarUrl}" alt="Аватар ${fullName}">
            ${tutor.is_online ? "<span></span>" : ""}
          </figure>
          <div>
            <h4><b>${fullName}</b></h4>
            <h5 class="ghost">Опыт: ${experienceMap[tutor.experience] || tutor.experience || "—"}</h5>
            <h5>${renderStars(tutor.rating ?? 0)} ${tutor.rating ?? "—"} <span class="ghost">(${tutor.reviews_count ?? 0} отзывов)</span></h5>
            <nav>${subjects}</nav>
          </div>
        </nav>
        <button type="button" class="ghost" data-recommend="${tutor.id}">
          <i class="material-symbols-rounded">thumb_up</i>
          ${tutor.recommendations_count ?? 0}
        </button>
      </header>

      ${mediaSection}

      <footer>
        <div>
          <h5>+7 (•••) •••-••-••</h5>
          <button type="button" class="link">Показать</button>
        </div>
        <button type="button">
          <i class="material-symbols-rounded">chat_bubble</i>
          Написать
        </button>
      </footer>

      <a href="/tutors/${tutor.id}">
        <div>
          <h5>Подробнее о репетиторе</h5>
          <i class="material-symbols-rounded">chevron_right</i>
        </div>
      </a>
    </article>
  `;
}

async function getTutors() {
  const container = document.getElementById("tutors-list");
  try {
    const tutors = await api.get("/tutors/");
    if (!tutors) throw new Error("Нет данных");
    container.innerHTML = tutors.map(renderTutorCard).join("");
  } catch (error) {
    console.error(error);
    notification(
      error.message || "Не удалось загрузить список репетиторов",
      "error",
    );
  }
}

spa(getTutors);
