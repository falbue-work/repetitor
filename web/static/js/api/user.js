import api from "./clients.js";
import notification from "/cdn/js/notification.js";

await api.fetchCurrentUser();
window.logout = api.logout.bind(api);

const forms = document.querySelectorAll('[data-replaced="profile-edit"]');

forms.forEach((form) => {
    form.addEventListener("submit", async (e) => {
        e.preventDefault();

        const firstNameInput =
            form.querySelector("#first_name") ||
            form.querySelector('[name="first_name"]');
        const phoneInput =
            form.querySelector("#phone") ||
            form.querySelector('[name="phone"]');

        if (!firstNameInput || !phoneInput) {
            console.error("Не найдены необходимые поля формы");
            notification("Ошибка: форма настроена неправильно", true);
            return;
        }

        const userData = {
            first_name: firstNameInput.value.trim(),
            phone: phoneInput.value.trim(),
        };

        try {
            const updatedUser = await api.patch("/users/me", userData);
            console.log("Пользователь обновлен:", updatedUser);
            notification("Данные обновлены");

            return updatedUser;
        } catch (error) {
            console.error("Ошибка при обновлении:", error.message);
            notification("Ошибка при обновлении данных", true);
            throw error;
        }
    });
});
