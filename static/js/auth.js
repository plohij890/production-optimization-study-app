(function () {
    document.querySelectorAll('[data-toggle-password]').forEach(function (btn) {
        const input = document.getElementById(btn.getAttribute('data-toggle-password'));
        if (!input) return;

        btn.addEventListener('click', function () {
            const show = input.type === 'password';
            input.type = show ? 'text' : 'password';
            btn.classList.toggle('is-visible', show);
            btn.setAttribute('aria-pressed', show ? 'true' : 'false');
            btn.setAttribute('aria-label', show ? 'Скрыть пароль' : 'Показать пароль');
            btn.title = show ? 'Скрыть пароль' : 'Показать пароль';
            input.focus();
        });
    });

    const form = document.querySelector('[data-check-passwords]');
    if (!form) return;

    const password = form.querySelector('input[name="password"]');
    const confirm = form.querySelector('input[name="confirm_password"]');
    const error = document.getElementById('password-error');
    if (!password || !confirm || !error) return;

    function check() {
        const mismatch = confirm.value !== '' && password.value !== confirm.value;
        error.hidden = !mismatch;
        confirm.classList.toggle('is-invalid', mismatch);
        return !mismatch;
    }

    form.addEventListener('submit', function (event) {
        if (!check()) {
            event.preventDefault();
            confirm.focus();
        }
    });

    password.addEventListener('input', check);
    confirm.addEventListener('input', check);
})();
