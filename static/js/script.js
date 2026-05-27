// Dark Mode Toggle
const toggleBtn = document.getElementById('darkModeToggle');

if (toggleBtn) {
    toggleBtn.addEventListener('click', () => {
        document.body.classList.toggle('dark-mode');
    });
}

// Loading Animation
window.addEventListener('load', () => {
    document.body.classList.add('loaded');
});