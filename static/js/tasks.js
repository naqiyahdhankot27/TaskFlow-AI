document.addEventListener("DOMContentLoaded", () => {
    const modal = document.getElementById("progressModal");
    const updateForm = document.getElementById("progressUpdateForm");
    const taskName = document.getElementById("modalTaskName");
    const statusField = document.getElementById("modalStatus");
    const progressField = document.getElementById("modalProgress");
    const progressValue = document.getElementById("modalProgressValue");
    const progressBar = document.getElementById("modalProgressBar");

    function updateProgressPreview() {
        progressValue.textContent = progressField.value;
        progressBar.style.width = `${progressField.value}%`;
        if (progressField.value === "100") statusField.value = "Done";
        else if (statusField.value === "Done") statusField.value = "In Progress";
    }

    document.querySelectorAll(".edit-task-button").forEach((button) => {
        button.addEventListener("click", () => {
            const taskId = button.dataset.taskId;
            taskName.textContent = button.dataset.taskTitle;
            statusField.value = button.dataset.taskStatus;
            progressField.value = button.dataset.taskProgress;
            updateForm.action = `/tasks/${taskId}/update`;
            updateProgressPreview();
            modal.classList.add("modal-visible");
            modal.setAttribute("aria-hidden", "false");
            document.body.classList.add("modal-open");
            statusField.focus();
        });
    });

    progressField?.addEventListener("input", updateProgressPreview);
    statusField?.addEventListener("change", () => {
        if (statusField.value === "Done") progressField.value = 100;
        updateProgressPreview();
    });

    function closeModal() {
        modal?.classList.remove("modal-visible");
        modal?.setAttribute("aria-hidden", "true");
        document.body.classList.remove("modal-open");
    }
    document.getElementById("closeProgressModal")?.addEventListener("click", closeModal);
    modal?.addEventListener("click", (event) => {
        if (event.target === modal) closeModal();
    });
    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape") closeModal();
    });

    document.querySelectorAll(".confirm-delete-form").forEach((form) => {
        form.addEventListener("submit", (event) => {
            if (!window.confirm("Delete this task? This action cannot be undone.")) {
                event.preventDefault();
            }
        });
    });
});