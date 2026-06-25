const ALL_GRADES = [
  "1",
  "2",
  "3",
  "4",
  "5",
  "6",
  "7",
  "8",
  "9",
  "10",
  "11",
  "ОГЭ",
  "ЕГЭ",
];

const SERVICE_TYPES = {
  LESSON: "Урок",
  FREE: "Пробный урок",
  EGE: "Подготовка к ЕГЭ (курс)",
  OGE: "Подготовка к ОГЭ (курс)",
};

const LESSON_DURATIONS = ["30 мин", "60 мин", "90 мин"];

function defaultRows() {
  return [
    {
      service: SERVICE_TYPES.LESSON,
      duration: "60 мин",
      lessons: "",
      price: "",
    },
    {
      service: SERVICE_TYPES.FREE,
      duration: "30 мин",
      lessons: "",
      price: "Бесплатно",
    },
  ];
}

const state = {};

const container = document.getElementById("subjects-container");
const tablesContainer = document.getElementById("price-tables");

// Обработка выбора предметов (event delegation — работает с динамически добавленными чекбоксами)
container.addEventListener("change", (e) => {
  const cb = e.target;
  if (cb.type !== "checkbox") return;

  const id = cb.value;
  const name = cb.dataset.name;

  if (cb.checked) {
    if (!state[id]) {
      state[id] = { name, rows: defaultRows(), grades: new Set(ALL_GRADES) };
    }
    renderTable(id);
  } else {
    delete state[id];
    const table = document.getElementById("price-table-" + id);
    if (table) table.remove();
  }

  // Ограничение max-selected
  const MAX = parseInt(container.getAttribute("data-max-selected") || "99", 10);
  const allCheckboxes = container.querySelectorAll('input[type="checkbox"]');
  const checkedCount = container.querySelectorAll(
    'input[type="checkbox"]:checked',
  ).length;
  allCheckboxes.forEach((sibling) => {
    if (!sibling.checked) sibling.disabled = checkedCount >= MAX;
  });
});

// =========================================================
// Инициализация из API (вызывается из register-tutor.js)
// =========================================================

window.initSubjects = function (categories) {
  container.innerHTML = "";

  categories.forEach((cat) => {
    const label = document.createElement("label");

    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.name = "subject";
    cb.value = String(cat.id);
    cb.dataset.name = cat.name;

    const span = document.createElement("span");
    const icon = document.createElement("i");
    icon.className = "material-symbols-rounded accent";
    icon.textContent = "book";
    span.appendChild(icon);
    span.appendChild(document.createTextNode(cat.name));

    label.appendChild(cb);
    label.appendChild(span);
    container.appendChild(label);
  });
};

// =========================================================
// Рендер таблицы предмета
// =========================================================

function renderTable(id) {
  const existing = document.getElementById("price-table-" + id);
  if (existing) existing.remove();

  const s = state[id];
  const wrap = document.createElement("div");
  wrap.id = "price-table-" + id;

  // Заголовок
  const header = document.createElement("header");

  const title = document.createElement("h4");
  title.className = "accent";
  const icon = document.createElement("i");
  icon.className = "material-symbols-rounded accent";
  icon.textContent = "book";
  title.appendChild(icon);
  title.appendChild(document.createTextNode(s.name));
  header.appendChild(title);

  const closeBtn = document.createElement("button");
  closeBtn.type = "button";
  closeBtn.className = "ghost";
  closeBtn.textContent = "×";
  closeBtn.addEventListener("click", () => {
    const cb = container.querySelector(`input[value="${id}"]`);
    if (cb) {
      cb.checked = false;
      cb.dispatchEvent(new Event("change", { bubbles: true }));
    }
    delete state[id];
    wrap.remove();
  });
  header.appendChild(closeBtn);
  wrap.appendChild(header);

  // Таблица цен
  const table = document.createElement("table");
  const thead = document.createElement("thead");
  thead.innerHTML =
    "<tr><th>Услуга</th><th>Время / Занятий</th><th>Цена</th><th></th></tr>";
  table.appendChild(thead);

  const tbody = document.createElement("tbody");
  tbody.id = "tbody-" + id;
  table.appendChild(tbody);
  wrap.appendChild(table);

  // Кнопка добавления строки
  const addRowBtn = document.createElement("button");
  addRowBtn.type = "button";
  addRowBtn.className = "link";
  addRowBtn.textContent = "+ Добавить строку";
  addRowBtn.addEventListener("click", () => {
    s.rows.push({
      service: SERVICE_TYPES.LESSON,
      duration: "60 мин",
      lessons: "",
      price: "",
    });
    renderRows(id);
  });
  wrap.appendChild(addRowBtn);

  // Классы для занятий
  const gradesLabel = document.createElement("h5");
  gradesLabel.className = "ghost";
  gradesLabel.textContent = "Классы для занятий";
  wrap.appendChild(gradesLabel);

  const gradesWrap = document.createElement("div");
  gradesWrap.id = "grades-" + id;
  wrap.appendChild(gradesWrap);

  tablesContainer.appendChild(wrap);

  renderRows(id);
  renderGrades(id);
}

function isCourse(service) {
  return service === SERVICE_TYPES.EGE || service === SERVICE_TYPES.OGE;
}

function renderRows(id) {
  const s = state[id];
  const tbody = document.getElementById("tbody-" + id);
  tbody.innerHTML = "";

  s.rows.forEach((row, idx) => {
    const tr = document.createElement("tr");

    // Услуга
    const tdService = document.createElement("td");
    const serviceSelect = document.createElement("select");

    Object.values(SERVICE_TYPES).forEach((val) => {
      const o = document.createElement("option");
      o.value = val;
      o.textContent = val;
      if (row.service === val) o.selected = true;
      serviceSelect.appendChild(o);
    });

    serviceSelect.addEventListener("change", () => {
      s.rows[idx].service = serviceSelect.value;
      if (isCourse(serviceSelect.value)) {
        s.rows[idx].duration = "";
        s.rows[idx].lessons = s.rows[idx].lessons || "";
      } else {
        s.rows[idx].duration = "60 мин";
        s.rows[idx].lessons = "";
      }
      syncPriceField(id, idx);
      renderRows(id);
    });

    tdService.appendChild(serviceSelect);
    tr.appendChild(tdService);

    // Время / Занятий
    const tdDur = document.createElement("td");

    if (isCourse(row.service)) {
      const lessonsInput = document.createElement("input");
      lessonsInput.type = "number";
      lessonsInput.min = "1";
      lessonsInput.placeholder = "Кол-во занятий";
      lessonsInput.dataset.lessonsField = `${id}-${idx}`;
      lessonsInput.value = row.lessons || "";
      lessonsInput.addEventListener("input", () => {
        const v = parseInt(lessonsInput.value, 10);
        if (isNaN(v) || v < 1) {
          lessonsInput.value = "";
          s.rows[idx].lessons = "";
        } else {
          lessonsInput.value = v;
          s.rows[idx].lessons = v;
        }
      });
      tdDur.appendChild(lessonsInput);
    } else {
      const durSelect = document.createElement("select");
      LESSON_DURATIONS.forEach((dur) => {
        const o = document.createElement("option");
        o.value = dur;
        o.textContent = dur;
        if (row.duration === dur) o.selected = true;
        durSelect.appendChild(o);
      });
      durSelect.addEventListener("change", () => {
        s.rows[idx].duration = durSelect.value;
      });
      tdDur.appendChild(durSelect);
    }

    tr.appendChild(tdDur);

    // Цена
    const tdPrice = document.createElement("td");
    const priceInput = document.createElement("input");
    priceInput.type = "text";
    priceInput.dataset.priceField = `${id}-${idx}`;
    const isFree = row.service === SERVICE_TYPES.FREE;
    priceInput.value = isFree ? "Бесплатно" : row.price || "";
    priceInput.disabled = isFree;
    priceInput.placeholder = isFree ? "" : "1000";

    priceInput.addEventListener("input", () => {
      priceInput.value = priceInput.value.replace(/\D/g, "");
      s.rows[idx].price = priceInput.value;
    });

    tdPrice.appendChild(priceInput);
    tr.appendChild(tdPrice);

    // Удалить
    const tdDel = document.createElement("td");
    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "link ghost material-symbols-rounded accent";
    delBtn.textContent = "delete";
    delBtn.addEventListener("click", () => {
      s.rows.splice(idx, 1);
      renderRows(id);
    });
    tdDel.appendChild(delBtn);
    tr.appendChild(tdDel);

    tbody.appendChild(tr);
  });
}

function syncPriceField(id, idx) {
  const s = state[id];
  const row = s.rows[idx];
  const priceInput = document.querySelector(
    `[data-price-field="${id}-${idx}"]`,
  );
  if (!priceInput) return;

  if (row.service === SERVICE_TYPES.FREE) {
    priceInput.value = "Бесплатно";
    priceInput.disabled = true;
    row.price = "Бесплатно";
  } else {
    priceInput.disabled = false;
    if (priceInput.value === "Бесплатно") priceInput.value = "";
    row.price = priceInput.value;
    priceInput.placeholder = "1000";
  }
}

function renderGrades(id) {
  const s = state[id];
  const gradesWrap = document.getElementById("grades-" + id);
  gradesWrap.innerHTML = "";

  ALL_GRADES.forEach((grade) => {
    const label = document.createElement("label");

    const checkbox = document.createElement("input");
    checkbox.type = "checkbox";
    checkbox.name = "grade";
    checkbox.value = grade;
    checkbox.checked = s.grades.has(grade);

    checkbox.addEventListener("change", () => {
      if (checkbox.checked) s.grades.add(grade);
      else s.grades.delete(grade);
    });

    const span = document.createElement("span");
    span.textContent = grade;

    label.appendChild(checkbox);
    label.appendChild(span);
    gradesWrap.appendChild(label);
  });
}
