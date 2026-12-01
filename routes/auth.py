"""Регистрация, вход и выход пользователя."""

import re

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from extensions import db
from models import User

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

USERNAME_PATTERN = re.compile(r'^[a-zA-Z0-9_]{3,}$')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Регистрирует нового пользователя и сразу выполняет вход."""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if not username or not USERNAME_PATTERN.match(username):
            flash('Некорректный логин (мин 3 символа, буквы/цифры/_)', 'error')
            return redirect(url_for('auth.register'))
        if len(password) < 6:
            flash('Пароль должен быть не менее 6 символов', 'error')
            return redirect(url_for('auth.register'))
        confirm = request.form.get('confirm_password')
        if confirm is not None and password != confirm:
            flash('Пароли не совпадают', 'error')
            return redirect(url_for('auth.register'))
        if User.query.filter_by(username=username).first():
            flash('Логин уже занят', 'error')
            return redirect(url_for('auth.register'))

        user = User.create(username, password)
        db.session.add(user)
        db.session.commit()
        login_user(user)
        return redirect('/')
    return render_template('register.html')


def safe_next_url(raw):
    """Возвращает безопасный относительный адрес перехода после входа.

    Внешние адреса и protocol-relative ссылки (//host, /\\host) отбрасываются,
    чтобы параметр next не использовался для открытого редиректа.
    """
    if not raw or not raw.startswith('/'):
        return '/'
    if raw.startswith('//') or raw.startswith('/\\'):
        return '/'
    return raw


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Выполняет вход по логину и паролю."""
    if request.method == 'POST':
        user = User.authenticate(request.form.get('username'),
                                 request.form.get('password'))
        if user is not None:
            login_user(user, remember=True)
            return redirect(safe_next_url(request.args.get('next')))
        flash('Неверный логин или пароль', 'error')
    return render_template('login.html')


@auth_bp.route('/logout', methods=['POST'])
def logout():
    """Завершает сессию пользователя."""
    logout_user()
    return redirect(url_for('auth.login'))


@auth_bp.route('/profile', methods=['GET'])
@login_required
def profile():
    """Возвращает краткие данные текущего пользователя."""
    return jsonify({
        "username": current_user.username,
        "created_at": current_user.created_at.isoformat(),
        "runs_count": len(current_user.runs),
    })
