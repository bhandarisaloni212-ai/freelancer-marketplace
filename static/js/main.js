// GuildBoard — small client-side niceties (no framework needed)

document.addEventListener("DOMContentLoaded", () => {
    // Auto-dismiss flash messages after a few seconds
    document.querySelectorAll(".flash").forEach((el, i) => {
        setTimeout(() => {
            el.style.transition = "opacity 0.4s ease";
            el.style.opacity = "0";
            setTimeout(() => el.remove(), 400);
        }, 4000 + i * 300);
    });

    // Confirm before accepting a proposal (it rejects all others for the job)
    document.querySelectorAll('form[action*="/accept"]').forEach((form) => {
        form.addEventListener("submit", (e) => {
            if (!confirm("Accept this proposal? All other proposals for this job will be rejected.")) {
                e.preventDefault();
            }
        });
    });

    // Confirm before marking a job complete
    document.querySelectorAll('form[action*="/complete"]').forEach((form) => {
        form.addEventListener("submit", (e) => {
            if (!confirm("Mark this job as completed?")) {
                e.preventDefault();
            }
        });
    });
});
