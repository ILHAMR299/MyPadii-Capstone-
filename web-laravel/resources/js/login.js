const password = document.querySelector('#password');
const toggle = document.querySelector('[data-password-toggle]');
const form = document.querySelector('#login-form');

toggle?.addEventListener('click', () => {
    const visible = password.type === 'password';
    password.type = visible ? 'text' : 'password';
    toggle.setAttribute('aria-pressed', String(visible));
    toggle.setAttribute('aria-label', visible ? 'Sembunyikan kata sandi' : 'Tampilkan kata sandi');
    toggle.querySelector('[data-eye-show]').hidden = visible;
    toggle.querySelector('[data-eye-hide]').hidden = !visible;
});

form?.addEventListener('submit', () => {
    const button = form.querySelector('.submit-button');
    button.disabled = true;
    button.querySelector('[data-submit-label]').textContent = 'Sedang masuk…';
});
