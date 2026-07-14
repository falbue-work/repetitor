import api from "./api/clients.js";
import notification from "/cdn/js/notification.js";
import { spa } from "/cdn/js/utils/spa.js";

const STORAGE_KEY = "selected_city";
const DEFAULT_CITY_INDEX = 0;

let currentCity = null;
let citiesData = [];

function getCurrentSubdomain() {
    const parts = window.location.hostname.split(".");
    return parts.length > 2 ? parts[0] : null;
}

function redirectToCitySubdomain(city) {
    const currentSubdomain = getCurrentSubdomain();
    if (currentSubdomain === city.subdomain) return;

    const domainParts = window.location.hostname.split(".");
    const mainDomain = domainParts.slice(-2).join(".");
    const newHostname = city.subdomain ? `${city.subdomain}.${mainDomain}` : mainDomain;

    const newUrl = `${window.location.protocol}//${newHostname}${window.location.pathname}${window.location.search}`;

    if (window.location.href !== newUrl) {
        window.location.href = newUrl;
    }
}

function saveSelectedCity(city) {
    try {
        localStorage.setItem(
            STORAGE_KEY,
            JSON.stringify({
                id: city.id,
                name: city.name,
                subdomain: city.subdomain,
            }),
        );
    } catch (e) {
        console.error("Save error", e);
    }
}

function getSavedCity() {
    try {
        const saved = localStorage.getItem(STORAGE_KEY);
        return saved ? JSON.parse(saved) : null;
    } catch (e) {
        return null;
    }
}

function renderCityList(cities) {
    const container = document.getElementById("cities");
    if (!container) return;

    container.innerHTML = "";

    cities.forEach((city) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "link-2";
        btn.textContent = city.name;
        btn.dataset.cityId = city.id;
        container.appendChild(btn);
    });
}

function updateCityUI(city) {
    if (!city) return;

    const cityTextSpan = document.getElementById("current-city-text");
    if (cityTextSpan) cityTextSpan.textContent = city.name;

    const addressEl = document.getElementById("address");
    if (addressEl) addressEl.textContent = city.address || "Адрес не указан";

    const phoneEl = document.getElementById("phone");
    if (phoneEl) phoneEl.textContent = city.phone || "Нет телефона";

    const buttons = document.querySelectorAll("#cities .link-2");
    buttons.forEach((btn) => {
        if (parseInt(btn.dataset.cityId) === city.id) {
            btn.classList.add("active");
        } else {
            btn.classList.remove("active");
        }
    });
}

function initCitySelector() {
    const detailsElement = document.querySelector("details");
    const container = document.getElementById("cities");

    if (container) {
        container.addEventListener("click", async (e) => {
            const btn = e.target.closest("button.link-2");
            if (!btn) return;

            const cityId = parseInt(btn.dataset.cityId);
            const selectedCity = citiesData.find((c) => c.id === cityId);

            if (!selectedCity) return;

            saveSelectedCity(selectedCity);
            currentCity = selectedCity;

            updateCityUI(selectedCity);

            if (detailsElement) detailsElement.removeAttribute("open");
            redirectToCitySubdomain(selectedCity);
        });
    }
}

async function init() {
    try {
        const response = await api.get("/cities/");
        citiesData = response.data || response;

        if (!citiesData || citiesData.length === 0) {
            throw new Error("Список городов пуст");
        }

        renderCityList(citiesData);

        const currentSubdomain = getCurrentSubdomain();
        const savedCity = getSavedCity();
        let targetCity = null;

        if (currentSubdomain) {
            targetCity = citiesData.find((c) => c.subdomain === currentSubdomain);
        }

        if (!targetCity && savedCity) {
            targetCity = citiesData.find((c) => c.id === savedCity.id);
        }

        if (!targetCity) {
            targetCity = citiesData[DEFAULT_CITY_INDEX];
        }

        currentCity = targetCity;
        saveSelectedCity(currentCity);
        updateCityUI(currentCity);
        initCitySelector();
    } catch (error) {
        console.error("Init error:", error);
        notification?.show("Ошибка загрузки городов", "error");
    }
}

spa(init);
