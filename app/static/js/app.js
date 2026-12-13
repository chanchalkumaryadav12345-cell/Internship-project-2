document.addEventListener("DOMContentLoaded", () => {
    // Initialize Lucide Icons
    if (window.lucide) {
        window.lucide.createIcons();
    }

    // Mobile sidebar drawer toggle
    const sidebar = document.getElementById("appSidebar");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggleBtn = document.getElementById("sidebarToggleBtn");

    function closeSidebar() {
        if (sidebar) sidebar.classList.remove("open");
        if (backdrop) backdrop.classList.remove("open");
    }

    if (toggleBtn && sidebar) {
        toggleBtn.addEventListener("click", () => {
            sidebar.classList.toggle("open");
            if (backdrop) backdrop.classList.toggle("open");
        });
    }

    if (backdrop) {
        backdrop.addEventListener("click", closeSidebar);
    }

    // Resume Raw Text Preview Modal Handler
    const previewButtons = document.querySelectorAll("[data-resume-preview]");
    const previewModalEl = document.getElementById("resumePreviewModal");
    if (previewButtons.length > 0 && previewModalEl && window.bootstrap) {
        const previewModal = new window.bootstrap.Modal(previewModalEl);
        const titleEl = document.getElementById("previewModalTitle");
        const metaEl = document.getElementById("previewModalMeta");
        const textEl = document.getElementById("previewModalText");
        const candidateLinkEl = document.getElementById("previewCandidateLink");

        previewButtons.forEach((btn) => {
            btn.addEventListener("click", async () => {
                const resumeId = btn.getAttribute("data-resume-preview");
                titleEl.textContent = "Loading resume preview...";
                metaEl.textContent = "";
                textEl.textContent = "Fetching extracted text...";
                candidateLinkEl.classList.add("d-none");
                previewModal.show();

                try {
                    const resp = await fetch(`/resumes/${resumeId}/preview`, {
                        headers: { Accept: "application/json" },
                    });
                    if (!resp.ok) throw new Error("Failed to fetch preview.");
                    const data = await resp.json();
                    titleEl.textContent = data.original_filename;
                    metaEl.textContent = `${data.file_type.toUpperCase()} • ${Math.max(1, Math.round(data.file_size / 1024))} KB • Uploaded ${data.uploaded_at}`;
                    textEl.textContent = data.extracted_text;
                    if (data.candidate_id) {
                        candidateLinkEl.href = `/candidates/${data.candidate_id}`;
                        candidateLinkEl.classList.remove("d-none");
                    }
                } catch (err) {
                    titleEl.textContent = "Preview Unavailable";
                    textEl.textContent = err.message || "Unable to load preview.";
                }
            });
        });
    }
});

/**
 * Render Chart.js analytics charts into canvas elements when present on the page.
 */
async function loadAnalyticsCharts(endpoint = "/api/analytics/charts") {
    if (!window.Chart) return;
    const uploadCanvas = document.getElementById("uploadActivityChart");
    const topSkillsCanvas = document.getElementById("topSkillsChart");
    const eduCanvas = document.getElementById("educationDistChart");
    const catCanvas = document.getElementById("skillCategoryChart");

    if (!uploadCanvas && !topSkillsCanvas && !eduCanvas && !catCanvas) return;

    try {
        const resp = await fetch(endpoint, { headers: { Accept: "application/json" } });
        if (!resp.ok) return;
        const data = await resp.json();

        const palette = [
            "#4f46e5", "#0f172a", "#0ea5e9", "#10b981",
            "#f59e0b", "#6366f1", "#ec4899", "#8b5cf6",
            "#14b8a6", "#64748b",
        ];

        if (uploadCanvas) {
            const labels = data.upload_activity.labels.length ? data.upload_activity.labels : ["No uploads yet"];
            const values = data.upload_activity.values.length ? data.upload_activity.values : [0];
            new Chart(uploadCanvas, {
                type: "line",
                data: {
                    labels,
                    datasets: [{
                        label: "Resumes Uploaded",
                        data: values,
                        borderColor: "#4f46e5",
                        backgroundColor: "rgba(79, 70, 229, 0.10)",
                        fill: true,
                        tension: 0.35,
                        pointRadius: 4,
                        pointBackgroundColor: "#4f46e5",
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: { beginAtZero: true, ticks: { precision: 0 } },
                        x: { grid: { display: false } },
                    },
                },
            });
        }

        if (topSkillsCanvas) {
            const labels = data.top_skills.labels.length ? data.top_skills.labels : ["No skills yet"];
            const values = data.top_skills.values.length ? data.top_skills.values : [0];
            new Chart(topSkillsCanvas, {
                type: "bar",
                data: {
                    labels,
                    datasets: [{
                        label: "Candidates",
                        data: values,
                        backgroundColor: "#4f46e5",
                        borderRadius: 6,
                    }],
                },
                options: {
                    indexAxis: "y",
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        x: { beginAtZero: true, ticks: { precision: 0 } },
                        y: { grid: { display: false } },
                    },
                },
            });
        }

        if (eduCanvas) {
            const labels = data.education_distribution.labels.length ? data.education_distribution.labels : ["No data"];
            const values = data.education_distribution.values.length ? data.education_distribution.values : [1];
            new Chart(eduCanvas, {
                type: "doughnut",
                data: {
                    labels,
                    datasets: [{
                        data: values,
                        backgroundColor: palette.slice(0, labels.length),
                        borderWidth: 2,
                        borderColor: "#ffffff",
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    cutout: "64%",
                    plugins: { legend: { position: "bottom" } },
                },
            });
        }

        if (catCanvas) {
            const labels = data.skill_categories.labels.length ? data.skill_categories.labels : ["No skills yet"];
            const values = data.skill_categories.values.length ? data.skill_categories.values : [0];
            new Chart(catCanvas, {
                type: "bar",
                data: {
                    labels,
                    datasets: [{
                        label: "Extracted Skill Mentions",
                        data: values,
                        backgroundColor: ["#0f172a", "#4f46e5", "#0ea5e9", "#10b981", "#f59e0b"],
                        borderRadius: 6,
                    }],
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: { legend: { display: false } },
                    scales: {
                        y: { beginAtZero: true, ticks: { precision: 0 } },
                        x: { grid: { display: false } },
                    },
                },
            });
        }
    } catch (err) {
        console.error("Analytics chart load error:", err);
    }
}
