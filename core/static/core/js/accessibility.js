document.addEventListener('DOMContentLoaded', function () {
    const highContrastToggle = document.getElementById('high-contrast-toggle');
    const largeTextToggle = document.getElementById('large-text-toggle');
    const body = document.body;

    // Load saved preferences
    if (localStorage.getItem('highContrast') === 'true') {
        body.classList.add('high-contrast');
        if (highContrastToggle) highContrastToggle.checked = true;
    }

    if (localStorage.getItem('largeText') === 'true') {
        body.classList.add('large-text');
        if (largeTextToggle) largeTextToggle.checked = true;
    }

    // Toggle High Contrast
    if (highContrastToggle) {
        highContrastToggle.addEventListener('change', function () {
            if (this.checked) {
                body.classList.add('high-contrast');
                localStorage.setItem('highContrast', 'true');
            } else {
                body.classList.remove('high-contrast');
                localStorage.setItem('highContrast', 'false');
            }
        });
    }

    // Toggle Large Text
    if (largeTextToggle) {
        largeTextToggle.addEventListener('change', function () {
            if (this.checked) {
                body.classList.add('large-text');
                localStorage.setItem('largeText', 'true');
            } else {
                body.classList.remove('large-text');
                localStorage.setItem('largeText', 'false');
            }
        });
    }
});
