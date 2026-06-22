console.log("REGISTER SCRIPT START");
const STORAGE_KEY = "tutor_registration";

/* ==========================================================
   STATE
========================================================== */

let state = {
    last_name: "",
    first_name: "",
    patronymic: "",

    email: "",
    phone: "",
    telegram: "",

    experience: null,
    status: null,

    education_place: "",
    about_text: "",

    password: "",

    subjects: {},
};

/* ==========================================================
   STORAGE
========================================================== */

function saveState() {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
}

function loadState() {
    const raw = localStorage.getItem(STORAGE_KEY);

    if (!raw) return;

    try {
        state = {
            ...state,
            ...JSON.parse(raw),
        };
    } catch (e) {
        console.error(e);
        localStorage.removeItem(STORAGE_KEY);
    }
}

/* ==========================================================
   PREVIEW CARD
========================================================== */

function updatePreview() {
    const nameBlock = document.querySelector('[data-replaced="register"] h4');
    const statusBlock = document.querySelector('[data-replaced="register"] h5.ghost');

    if (nameBlock) {
        const fio = [state.last_name, state.first_name, state.patronymic].filter(Boolean).join(" ");

        nameBlock.textContent = fio || "Ваше имя появиться здесь";
    }

    if (statusBlock) {
        const map = {
            student: "Студент",
            graduate: "Выпускник",
            school_teacher: "Учитель школы",
            university_teacher: "Преподаватель ВУЗа",
            private_specialist: "Частный специалист",
        };

        statusBlock.textContent = map[state.status] || "Статус не выбран";
    }
}

/* ==========================================================
   INPUTS
========================================================== */

function initInputs() {
    const fields = ["last_name", "first_name", "patronymic", "email", "phone", "telegram", "education_place", "about_text", "password"];

    fields.forEach((name) => {
        const el = document.querySelector(`[name="${name}"]`);

        if (!el) return;

        el.value = state[name] || "";

        el.addEventListener("input", () => {
            state[name] = el.value;

            saveState();
            updatePreview();
        });
    });
}

/* ==========================================================
   EXPERIENCE
========================================================== */

function initExperience() {
    document.querySelectorAll('input[name="experience"]').forEach((radio) => {
        if (radio.value === state.experience) {
            radio.checked = true;
        }

        radio.addEventListener("change", () => {
            state.experience = radio.value;
            saveState();
        });
    });
}

/* ==========================================================
   STATUS
========================================================== */

function initStatus() {
    document.querySelectorAll('input[name="status"]').forEach((radio) => {
        if (radio.value === state.status) {
            radio.checked = true;
        }

        radio.addEventListener("change", () => {
            state.status = radio.value;

            saveState();
            updatePreview();
        });
    });
}

/* ==========================================================
   SUBJECTS
========================================================== */

const ALL_GRADES = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "ОГЭ", "ЕГЭ"];

const SERVICE_TYPES = {
    LESSON: "lesson",
    TRIAL: "trial",
};

function createDefaultSubject(name) {
    return {
        name,
        grades: [...ALL_GRADES],
        services: [
            {
                service_type: SERVICE_TYPES.LESSON,
                price: null,
            },
            {
                service_type: SERVICE_TYPES.TRIAL,
                price: 0,
            },
        ],
    };
}

function initSubjects() {
    const container = document.getElementById("subjects-container");

    console.log("subjects init", container);

    if (!container) return;

    container.querySelectorAll('input[name="subject"]').forEach((cb) => {
        const id = cb.value;

        if (state.subjects[id]) {
            cb.checked = true;
        }

        cb.addEventListener("change", () => {
            if (cb.checked) {
                if (Object.keys(state.subjects).length >= 3) {
                    cb.checked = false;
                    alert("Можно выбрать максимум 3 предмета");
                    return;
                }

                state.subjects[id] = createDefaultSubject(cb.dataset.name);

                renderTable(id);
            } else {
                delete state.subjects[id];
                document.getElementById(`price-table-${id}`)?.remove();
            }

            saveState();
        });
    });

    Object.keys(state.subjects).forEach((id) => renderTable(id));
}

/* ==========================================================
   PRICE TABLE RENDER (🔥 НЕДОСТАЮЩАЯ ЧАСТЬ)
========================================================== */

function renderTable(subjectId) {
    const subject = state.subjects[subjectId];
    if (!subject) return;

    let table = document.getElementById(`price-table-${subjectId}`);

    if (!table) {
        table = document.createElement("div");
        table.className = "price-table";
        table.id = `price-table-${subjectId}`;

        document.getElementById("price-tables")?.appendChild(table);
    }

    table.innerHTML = `
        <header>
            <h4>${subject.name}</h4>
        </header>
        <section>
            <table>
                <thead>
                    <tr>
                        <th>Класс</th>
                        <th>Занятие</th>
                        <th>Пробное</th>
                    </tr>
                </thead>
                <tbody>
                    ${renderRows(subjectId)}
                </tbody>
            </table>
        </section>
    `;
}

function renderRows(subjectId) {
    const subject = state.subjects[subjectId];
    if (!subject) return "";

    return renderGrades(subject.grades, subjectId);
}

function renderGrades(grades, subjectId) {
    const subject = state.subjects[subjectId];
    if (!subject) return "";

    return grades
        .map((grade) => {
            const lesson = subject.services.find((s) => s.service_type === SERVICE_TYPES.LESSON);

            const trial = subject.services.find((s) => s.service_type === SERVICE_TYPES.TRIAL);

            return `
                <tr>
                    <td>${grade}</td>

                    <td>
                        <input
                            type="number"
                            min="0"
                            value="${lesson?.price ?? ""}"
                            data-subject="${subjectId}"
                            data-type="lesson"
                            onchange="updatePrice(event)"
                        />
                    </td>

                    <td>
                        <input
                            type="number"
                            min="0"
                            value="${trial?.price ?? 0}"
                            data-subject="${subjectId}"
                            data-type="trial"
                            onchange="updatePrice(event)"
                        />
                    </td>
                </tr>
            `;
        })
        .join("");
}

/* ==========================================================
   PRICE UPDATE
========================================================== */

function updatePrice(event) {
    const el = event.target;

    const subjectId = el.dataset.subject;
    const type = el.dataset.type;

    const subject = state.subjects[subjectId];
    if (!subject) return;

    const service = subject.services.find((s) => (type === "lesson" ? s.service_type === SERVICE_TYPES.LESSON : s.service_type === SERVICE_TYPES.TRIAL));

    if (!service) return;

    service.price = Number(el.value);

    saveState();
}

/* ==========================================================
   BUILD PAYLOAD
========================================================== */

function buildPayload() {
    return {
        ...state,
    };
}

/* ==========================================================
   REGISTER
========================================================== */

async function registerTutor() {
    try {
        const response = await fetch("/api/v1/auth/register-tutor", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(buildPayload()),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Ошибка регистрации");
        }

        localStorage.removeItem(STORAGE_KEY);

        alert("Регистрация завершена");
        window.location.href = "/cabinet";
    } catch (e) {
        console.error(e);
        alert(e.message || "Ошибка регистрации");
    }
}

/* ==========================================================
   INIT
========================================================== */

document.addEventListener("DOMContentLoaded", () => {
    try {
        loadState();

        initInputs();
        initExperience();
        initStatus();
        initSubjects();

        updatePreview();

        document.getElementById("register-btn")?.addEventListener("click", registerTutor);

        console.log("REGISTER SCRIPT INIT DONE");
    } catch (e) {
        console.error("INIT ERROR:", e);
    }
});
