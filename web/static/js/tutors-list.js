import api from "./api/clients.js";
import notification from "/cdn/js/notification.js";
import { spa } from "/cdn/js/utils/spa.js";

const URL = window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1" ? "http://localhost:8000" : "https://api.repetitor.my";

// Константы пагинации
const TUTOR_LIMIT = 6;
let currentOffset = 0;
let isLoading = false;
let hasMore = true; // Флаг, есть ли еще данные для загрузки

const experienceMap = {
    less_than_year: "Меньше года",
    one_three_years: "1–3 года",
    three_five_years: "3–5 лет",
    five_ten_years: "5–10 лет",
    ten_plus_years: "Более 10 лет",
};

const lessonTypes = {
    lesson: "Урок",
    ega: "ЕГЭ",
    trial: "Пробный Урок",
};

// HTML шаблон рекламного блока
const AD_BLOCK_HTML = `
<article class="ads">
    <header>
        <nav>
            <h4 id="ads-title">
                <b id="ads-title-text">Реклама</b>
                <span class="placeholder">Реклама</span>
            </h4>
            <button type="button" class="ghost close" onclick="this.closest('.ads').style.display = 'none'">
                <i class="material-symbols-rounded">close</i>
            </button>
        </nav>
    </header>
    <section>
        <h5 class="ghost" id="ads-description">Описание рекламы</h5>
        <a href="" class="link" id="ads-button">Текст кнопки <i class="material-symbols-rounded">chevron_right</i></a>
    </section>
</article>
`;

function renderPriceList(tutor) {
    let html = "";
    const subjects = tutor.subjects || [];
    for (const subject of subjects) {
        for (const service of subject.services) {
            const lessonType = service.service_type;
            const lessonTypeLabel = lessonTypes[lessonType] || lessonType;
            let price = service.price;
            if (price === 0) price = "Бесплатно";

            const lessonTime = service.duration_minutes;
            const lessonTimeDisplay = typeof lessonTime === "number" ? `${lessonTime} мин` : lessonTime;

            html += `
        <nav>
          <h5 class="ghost">${lessonTypeLabel} ${lessonTimeDisplay} ${subject.category_name}</h5>
          <h5><b>${price}</b></h5>
        </nav>`;
        }
    }
    return html;
}

function renderStars(rating) {
    const full = Math.min(5, Math.max(0, Math.round(rating)));
    return "★".repeat(full) + "☆".repeat(5 - full);
}

function renderTutorCard(tutor) {
    const firstName = tutor.user?.first_name || "";
    const lastName = tutor.user?.last_name || "";
    const patronymic = tutor.user?.patronymic || "";
    const fullName = [lastName, firstName, patronymic].filter(Boolean).join(" ");

    const avatarUrl = tutor.avatar_url || `https://ui-avatars.com/api/?name=${encodeURIComponent(firstName + "+" + lastName)}&background=b9f8cf&color=00a63e&size=64&bold=true`;

    const subjects = (tutor.subjects || [])
        .slice(0, 3)
        .map((s) => `<h5 class="placeholder">${s.category_name}</h5>`)
        .join("");

    const mediaItems = (tutor.media || []).slice(0, 8);
    const mediaSection =
        mediaItems.length > 0
            ? `
      <section>
        <header>
          <nav>
            <h5 class="ghost">ПРИМЕРЫ РАБОТ</h5>
            <h5 class="placeholder yellow"><i class="material-symbols-rounded">star</i> ТОП</h5>
          </nav>
        </header>
        <div>
          ${mediaItems
              .map(
                  (m) => `
            <figure>
              <img src="${URL}${m.url}" alt="${m.title}" loading="lazy">
              ${m.type === "video" ? '<i class="material-symbols-rounded">play_circle</i>' : ""}
              <span><i class="material-symbols-rounded">thumb_up</i>${m.likes_count ?? 0}</span>
              <figcaption><h6>${m.title}</h6></figcaption>
            </figure>
          `,
              )
              .join("")}
        </div>
      </section>`
            : "";

    return `
    <article>
      <a class="link header" href="/tutor/${tutor.id}">
        <nav>
          <figure>
            <img src="${avatarUrl}" alt="Аватар ${fullName}">
            ${tutor.is_online ? "<span></span>" : ""}
          </figure>
          <div>
            <div>
              <h4><b>${fullName}</b></h4>
              <h5 class="ghost">Опыт: ${experienceMap[tutor.experience] || tutor.experience || "—"}</h5>
            </div>
            <div>
              <h5>${renderStars(tutor.rating ?? 0)} ${tutor.rating ?? "—"} <span class="ghost">(${tutor.reviews_count ?? 0} отзывов)</span></h5>
              <nav>${subjects}</nav>
            </div>
          </div>
        </nav>
        <button type="button" class="ghost" data-recommend="${tutor.id}">
          <i class="material-symbols-rounded">thumb_up</i>
          ${tutor.recommendations_count ?? 0}
        </button>
      </a>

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

      <details>
        <summary>
          <h5 class="link">Подробнее о репетиторе</h5>
          <i class="material-symbols-rounded accent">chevron_right</i>
        </summary>
        <section>
          <div>
            <h5><i class="material-symbols-rounded accent">school</i><b>Образование</b></h5>
            <h5 class="ghost">${tutor.education_place}</h5>
          </div>
          <div>
            <h5><i class="material-symbols-rounded accent">school</i><b>О себе</b></h5>
            <h5 class="ghost">${tutor.about_text}</h5>
          </div>
          <div>
            <h5><i class="material-symbols-rounded accent">currency_ruble</i><b>Прайс-лист</b></h5>
            <div>${renderPriceList(tutor)}</div>
          </div>
        </section>
      </details>
    </article>
  `;
}

/**
 * Формирует HTML из массива репетиторов, вставляя рекламу после каждых 3-х
 */
function renderTutorsWithAds(tutors) {
    let html = "";
    tutors.forEach((tutor, index) => {
        html += renderTutorCard(tutor);
        // Вставляем рекламу после каждого 3-го элемента (индексы 2, 5, 8...)
        // Но только если это не самый последний элемент в загруженной пачке (опционально, но логично)
        if ((index + 1) % 3 === 0) {
            html += AD_BLOCK_HTML;
        }
    });
    return html;
}

/**
 * Основная функция загрузки данных
 * @param {boolean} append - Если true, добавляет к существующему списку. Если false - очищает и рендерит заново.
 */
async function getTutors(append = false) {
    if (isLoading || (!hasMore && append)) return;

    const container = document.getElementById("tutors-list");
    if (!container) return;

    isLoading = true;

    // Показываем индикатор загрузки (опционально)
    if (!append) container.innerHTML = '<div style="padding:20px;text-align:center;">Загрузка...</div>';

    try {
        // Используем параметры limit и offset согласно вашему API
        const params = new URLSearchParams({
            limit: TUTOR_LIMIT,
            offset: currentOffset,
        });

        // Сюда можно добавить другие фильтры, если они есть в URL или стейте
        // if (categoryId) params.append('category_id', categoryId);

        const response = await api.get(`/tutors/?${params.toString()}`);

        // Адаптируйте проверку данных под структуру ответа вашего API
        // Обычно это response.data.results или просто response, если api.get возвращает сразу массив
        const tutors = Array.isArray(response) ? response : response.results || [];

        if (!tutors || tutors.length === 0) {
            if (!append) container.innerHTML = '<div style="padding:20px;text-align:center;">Репетиторы не найдены</div>';
            hasMore = false;
        } else {
            const htmlChunk = renderTutorsWithAds(tutors);

            if (append) {
                // Удаляем старый sentinel перед добавлением нового контента
                const oldSentinel = document.getElementById("scroll-sentinel");
                if (oldSentinel) oldSentinel.remove();

                container.insertAdjacentHTML("beforeend", htmlChunk);
            } else {
                container.innerHTML = htmlChunk;
            }

            // Обновляем состояние пагинации
            currentOffset += tutors.length;

            // Если вернулось меньше чем limit, значит данные закончились
            if (tutors.length < TUTOR_LIMIT) {
                hasMore = false;
            } else {
                // Добавляем sentinel для следующего триггера бесконечного скролла
                container.insertAdjacentHTML("beforeend", '<div id="scroll-sentinel" style="height: 1px;"></div>');
                observeSentinel();
            }
        }
    } catch (error) {
        console.error(error);
        notification(error.message || "Не удалось загрузить список репетиторов", "error");
        if (!append) container.innerHTML = "";
    } finally {
        isLoading = false;
    }
}

// Настройка Intersection Observer для автоподгрузки
let observer;
function observeSentinel() {
    if (observer) observer.disconnect();

    const sentinel = document.getElementById("scroll-sentinel");
    if (!sentinel) return;

    observer = new IntersectionObserver(
        (entries) => {
            if (entries[0].isIntersecting && !isLoading && hasMore) {
                getTutors(true);
            }
        },
        {
            rootMargin: "200px", // Начинаем грузить заранее, не дожидаясь полного упора в дно
        },
    );

    observer.observe(sentinel);
}

// Инициализация через SPA роутер
spa(() => {
    // Сбрасываем состояние при переходе на страницу
    currentOffset = 0;
    hasMore = true;
    isLoading = false;
    if (observer) observer.disconnect();

    getTutors(false);
});
