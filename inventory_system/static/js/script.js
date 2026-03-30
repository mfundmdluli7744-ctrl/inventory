// Global JS for animations and form handling

document.addEventListener('DOMContentLoaded', function() {
    // Fade out flash messages automatically
    const flashes = document.querySelectorAll('.flash');
    flashes.forEach(flash => {
        setTimeout(() => {
            flash.style.opacity = '0';
            flash.style.transition = 'opacity 0.5s ease';
            setTimeout(() => flash.remove(), 500);
        }, 5000);
    });

    // Confirmation for delete actions (handled by inline onsubmit in HTML usually)
});
