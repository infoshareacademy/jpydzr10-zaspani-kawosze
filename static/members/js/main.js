document.addEventListener("DOMContentLoaded", () => {
    document.body.classList.add("page-ready");

    const scheduleDialog = document.querySelector("#schedule-dialog");
    const selectedActivity = document.querySelector("#schedule-dialog-activity");
    const activityInput = document.querySelector("#schedule-activity-input");
    const dayInput = document.querySelector("#schedule-day-input");
    const timeInput = document.querySelector("#schedule-time-input");

    if (scheduleDialog && selectedActivity) {
        document.querySelectorAll(".schedule-activity").forEach((button) => {
            button.addEventListener("click", () => {
                selectedActivity.textContent = button.textContent.trim();
                if (activityInput && dayInput && timeInput) {
                    activityInput.value = button.dataset.activity;
                    dayInput.value = button.dataset.day;
                    timeInput.value = button.dataset.time;
                }
                scheduleDialog.showModal();
            });
        });
    }

    const notificationSelect = document.querySelector("#id_notification_method");
    if (notificationSelect) {
        const wrapper = document.createElement("div");
        wrapper.className = "coffee-select";

        const trigger = document.createElement("button");
        trigger.type = "button";
        trigger.className = "coffee-select-trigger";
        trigger.setAttribute("aria-haspopup", "listbox");
        trigger.setAttribute("aria-expanded", "false");
        trigger.setAttribute(
            "aria-label",
            notificationSelect.labels?.[0]?.textContent.trim() || "Notification method",
        );

        const menu = document.createElement("div");
        menu.className = "coffee-select-menu";
        menu.setAttribute("role", "listbox");
        menu.hidden = true;

        const closeMenu = () => {
            menu.hidden = true;
            trigger.setAttribute("aria-expanded", "false");
        };

        Array.from(notificationSelect.options).forEach((selectOption) => {
            const option = document.createElement("button");
            option.type = "button";
            option.className = "coffee-select-option";
            option.dataset.value = selectOption.value;
            option.textContent = selectOption.textContent;
            option.setAttribute("role", "option");

            const setSelectedState = () => {
                const isSelected = notificationSelect.value === selectOption.value;
                option.classList.toggle("selected", isSelected);
                option.setAttribute("aria-selected", String(isSelected));
                if (isSelected) {
                    trigger.textContent = selectOption.textContent;
                }
            };

            option.addEventListener("click", () => {
                notificationSelect.value = selectOption.value;
                notificationSelect.dispatchEvent(new Event("change", { bubbles: true }));
                menu.querySelectorAll(".coffee-select-option").forEach((item) => {
                    item.classList.toggle("selected", item === option);
                    item.setAttribute("aria-selected", String(item === option));
                });
                trigger.textContent = selectOption.textContent;
                closeMenu();
                trigger.focus();
            });

            setSelectedState();
            menu.appendChild(option);
        });

        trigger.addEventListener("click", () => {
            const willOpen = menu.hidden;
            menu.hidden = !willOpen;
            trigger.setAttribute("aria-expanded", String(willOpen));
            if (willOpen) {
                menu.querySelector(".selected")?.focus();
            }
        });

        wrapper.addEventListener("keydown", (event) => {
            if (event.key === "Escape") {
                closeMenu();
                trigger.focus();
            }
        });

        document.addEventListener("click", (event) => {
            if (!wrapper.contains(event.target)) {
                closeMenu();
            }
        });

        notificationSelect.classList.add("native-coffee-select");
        notificationSelect.insertAdjacentElement("afterend", wrapper);
        wrapper.append(trigger, menu);
    }
});
