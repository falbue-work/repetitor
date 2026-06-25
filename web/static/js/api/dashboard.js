import api from "./clients.js";
import notification from "/cdn/js/notification.js";

const BASE_URL =
    window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1"
        ? "http://localhost:8000"
        : "https://api.repetitor.my";

// =========================================================
// Рендер сетки медиа
// =========================================================

function renderMediaItem(media) {
    const isVideo = media.type === "video";
    return `
        <figure data-media-id="${media.id}">
            <div>
                <img src="${media.url}" alt="${media.title}" loading="lazy">
                ${isVideo ? '<i class="material-symbols-rounded">play_circle</i>' : ""}
            </div>
            <figcaption>
                <h6>${media.title}</h6>
                <nav>
                    <span><i class="material-symbols-rounded">thumb_up</i>${media.likes_count}</span>
                    <button type="button" class="link" data-delete-media="${media.id}" title="Удалить">
                        <i class="material-symbols-rounded">delete</i>
                    </button>
                </nav>
            </figcaption>
        </figure>
    `;
}

function renderMediaGrid(items) {
    const grid = document.getElementById("media-grid");
    if (!grid) return;
    grid.innerHTML =
        items.length === 0
            ? '<h5 class="ghost" style="padding: var(--padding) 0">Нет загруженных материалов</h5>'
            : items.map(renderMediaItem).join("");
}

// =========================================================
// Загрузка файла
// =========================================================

async function uploadFile(file, mediaType) {
    const formData = new FormData();
    formData.append("file", file);
    formData.append("title", file.name.replace(/\.[^.]+$/, ""));
    formData.append("media_type", mediaType);

    const token = localStorage.getItem("access_token");
    const response = await fetch(`${BASE_URL}/media/upload`, {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: formData,
    });

    if (!response.ok) {
        const err = await response.json().catch(() => ({}));
        throw new Error(err.detail || `Ошибка: ${response.status}`);
    }
    return response.json();
}

function detectMediaType(file) {
    return file.type.startsWith("video/") ? "video" : "photo";
}

async function handleUpload(file, mediaType) {
    const zone = document.querySelector("[data-upload-zone]");
    const iconEl = zone?.querySelector("i.material-symbols-rounded");
    const textEl = zone?.querySelector("h5");

    if (zone) zone.style.pointerEvents = "none";
    if (iconEl) iconEl.textContent = "hourglass_empty";
    if (textEl) textEl.textContent = `Загружаем ${file.name}...`;

    try {
        const media = await uploadFile(file, mediaType);
        notification("Файл загружен!");

        const grid = document.getElementById("media-grid");
        const emptyMsg = grid?.querySelector("h5.ghost");
        if (emptyMsg) emptyMsg.remove();
        grid?.insertAdjacentHTML("afterbegin", renderMediaItem(media));
    } catch (err) {
        console.error("Ошибка загрузки:", err);
        notification(err.message || "Не удалось загрузить файл", true);
    } finally {
        if (zone) zone.style.pointerEvents = "";
        if (iconEl) iconEl.textContent = "cloud_upload";
        if (textEl) textEl.textContent = "Перетащите файл или нажмите";
    }
}

// =========================================================
// Зона загрузки (drag & drop + click)
// =========================================================

function initUploadZone() {
    const zone = document.querySelector("[data-upload-zone]");
    const fileInput = document.getElementById("media-file-input");
    if (!zone || !fileInput) return;

    // Клик по зоне (не по кнопкам) → открыть файловый диалог
    zone.addEventListener("click", (e) => {
        if (e.target.closest("button")) return;
        fileInput.accept = "image/jpeg,image/png,image/webp,video/mp4";
        delete fileInput.dataset.selectedType;
        fileInput.click();
    });

    // Кнопки Фото / Видео
    zone.querySelectorAll("[data-media-type]").forEach((btn) => {
        btn.addEventListener("click", (e) => {
            e.stopPropagation();
            const type = btn.dataset.mediaType;
            fileInput.accept =
                type === "photo" ? "image/jpeg,image/png,image/webp" : "video/mp4,video/webm";
            fileInput.dataset.selectedType = type;
            fileInput.click();
        });
    });

    // Выбор через input
    fileInput.addEventListener("change", () => {
        const file = fileInput.files[0];
        if (!file) return;
        const mediaType = fileInput.dataset.selectedType || detectMediaType(file);
        handleUpload(file, mediaType);
        fileInput.value = "";
    });

    // Drag & Drop
    zone.addEventListener("dragover", (e) => {
        e.preventDefault();
        zone.classList.add("drag-over");
    });
    zone.addEventListener("dragleave", () => zone.classList.remove("drag-over"));
    zone.addEventListener("drop", (e) => {
        e.preventDefault();
        zone.classList.remove("drag-over");
        const file = e.dataTransfer.files[0];
        if (file) handleUpload(file, detectMediaType(file));
    });
}

// =========================================================
// Удаление медиа
// =========================================================

document.addEventListener("click", async (e) => {
    const btn = e.target.closest("[data-delete-media]");
    if (!btn) return;

    if (!confirm("Удалить материал?")) return;

    const mediaId = btn.dataset.deleteMedia;
    try {
        await api.delete(`/media/${mediaId}`);
        btn.closest("figure")?.remove();
        notification("Материал удалён");
    } catch (err) {
        notification(err.message || "Ошибка удаления", true);
    }
});

// =========================================================
// Инициализация
// =========================================================

async function initDashboard() {
    try {
        const tutor = await api.get("/tutors/me");
        renderMediaGrid(tutor.media || []);
        initUploadZone();
    } catch (err) {
        // Если не репетитор — скрываем секцию медиа
        const mediaSection = document.querySelector("[data-upload-zone]")?.closest("section");
        if (mediaSection) mediaSection.hidden = true;
        console.warn("Медиа-раздел недоступен:", err.message);
    }
}

initDashboard();
