// Theme's 404 is the one page of theme's public shell a hub still draws, and
// that shell does not know the theme the hub keeps (scripts.js). Without this
// a visitor on the dark theme lands on a white card.
try {
    let chosen = window.localStorage.getItem('hub-theme');
    if (chosen === 'system') {
        chosen = window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
    }
    document.documentElement.setAttribute('data-bs-theme', chosen === 'dark' ? 'dark' : 'light');
} catch (error) {
    // Storage blocked: light, as the page was drawn.
}
