document.addEventListener("DOMContentLoaded", function () {
    const timer = document.getElementById("timer");
    const quizForm = document.getElementById("quiz-form");

    if (!timer || !quizForm) return;

    let remaining = 300;

    const interval = setInterval(function () {
        const minutes = Math.floor(remaining / 60);
        const seconds = remaining % 60;

        timer.textContent =
            String(minutes).padStart(2, "0") + ":" +
            String(seconds).padStart(2, "0");

        if (remaining <= 0) {
            clearInterval(interval);
            quizForm.submit();
            return;
        }

        remaining--;
    }, 1000);
});