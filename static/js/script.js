document.addEventListener("DOMContentLoaded", () => {
    const todayLabel = document.getElementById("todayLabel");
    if (todayLabel) {
        todayLabel.textContent = new Intl.DateTimeFormat(undefined, {
            weekday: "short", month: "short", day: "numeric"
        }).format(new Date());
    }

    const savedTheme = localStorage.getItem("taskflow-theme");
    if (savedTheme === "light") document.body.classList.add("light-theme");
    const themeToggle = document.getElementById("themeToggle");
    themeToggle?.addEventListener("click", () => {
        document.body.classList.toggle("light-theme");
        localStorage.setItem(
            "taskflow-theme",
            document.body.classList.contains("light-theme") ? "light" : "dark"
        );
    });

    document.getElementById("menuToggle")?.addEventListener("click", () => {
        document.getElementById("sidebar")?.classList.toggle("sidebar-open");
    });

    document.querySelectorAll(".flash-close").forEach((button) => {
        button.addEventListener("click", () => button.closest(".flash-message")?.remove());
    });
    window.setTimeout(() => {
        document.querySelectorAll(".flash-message").forEach((message) => {
            message.classList.add("flash-fade");
            window.setTimeout(() => message.remove(), 350);
        });
    }, 4200);

    document.querySelectorAll(".count-up").forEach((element) => {
        const target = Number(element.dataset.count || 0);
        const startTime = performance.now();
        const duration = 650;
        function animateNumber(now) {
            const progress = Math.min((now - startTime) / duration, 1);
            element.textContent = Math.round(target * (1 - Math.pow(1 - progress, 3)));
            if (progress < 1) requestAnimationFrame(animateNumber);
        }
        requestAnimationFrame(animateNumber);
    });

    document.querySelectorAll("[data-width]").forEach((bar) => {
        requestAnimationFrame(() => { bar.style.width = bar.dataset.width; });
    });

    const createForm = document.querySelector(".task-form");
    const progressSlider = document.getElementById("progress");
    const progressValue = document.getElementById("progressValue");
    const statusSelect = document.getElementById("status");
    if (progressSlider && progressValue) {
        progressSlider.addEventListener("input", () => {
            progressValue.textContent = progressSlider.value;
            if (progressSlider.value === "100" && statusSelect) statusSelect.value = "Done";
            else if (statusSelect?.value === "Done") statusSelect.value = "In Progress";
        });
        statusSelect?.addEventListener("change", () => {
            if (statusSelect.value === "Done") {
                progressSlider.value = 100;
                progressValue.textContent = "100";
            }
        });
    }
    createForm?.addEventListener("submit", (event) => {
        const deadline = document.getElementById("due_date")?.value;
        if (deadline && deadline < new Date().toISOString().slice(0, 10)) {
            const confirmed = window.confirm("This deadline is in the past. Create the task anyway?");
            if (!confirmed) event.preventDefault();
        }
    });
});