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
});
