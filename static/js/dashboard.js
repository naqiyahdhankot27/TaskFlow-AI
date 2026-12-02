document.addEventListener("DOMContentLoaded", () => {
    const canvas = document.getElementById("taskStatusChart");
    if (!canvas || !window.taskFlowChartData) return;

    // Draw a small doughnut chart using the browser canvas API (no external chart service).
    const chartContext = canvas.getContext("2d");
    const values = window.taskFlowChartData.statusValues;
    const colors = ["#8b7cff", "#43c6ac", "#ffb86b"];
    const total = values.reduce((sum, value) => sum + value, 0);
    const ratio = window.devicePixelRatio || 1;

    function drawChart() {
        const bounds = canvas.getBoundingClientRect();
        canvas.width = Math.max(bounds.width, 220) * ratio;
        canvas.height = 230 * ratio;
        chartContext.setTransform(ratio, 0, 0, ratio, 0, 0);
        chartContext.clearRect(0, 0, canvas.width, canvas.height);
        const centerX = bounds.width / 2;
        const centerY = 112;
        const radius = 78;
        const thickness = 22;

        if (total === 0) {
            chartContext.beginPath();
            chartContext.arc(centerX, centerY, radius, 0, Math.PI * 2);
            chartContext.strokeStyle = "#34394d";
            chartContext.lineWidth = thickness;
            chartContext.stroke();
        } else {
            let startAngle = -Math.PI / 2;
            values.forEach((value, index) => {
                if (!value) return;
                const endAngle = startAngle + (value / total) * Math.PI * 2;
                chartContext.beginPath();
                chartContext.arc(centerX, centerY, radius, startAngle, endAngle);
                chartContext.strokeStyle = colors[index];
                chartContext.lineWidth = thickness;
                chartContext.lineCap = "round";
                chartContext.stroke();
                startAngle = endAngle;
            });
        }

        chartContext.textAlign = "center";
        chartContext.fillStyle = getComputedStyle(document.body).getPropertyValue("--text-primary").trim() || "#f7f7ff";
        chartContext.font = "700 30px Inter, system-ui, sans-serif";
        chartContext.fillText(String(total), centerX, centerY + 7);
        chartContext.fillStyle = "#9298b3";
        chartContext.font = "11px Inter, system-ui, sans-serif";
        chartContext.fillText("TOTAL TASKS", centerX, centerY + 28);
    }

    drawChart();
    window.addEventListener("resize", drawChart);
});