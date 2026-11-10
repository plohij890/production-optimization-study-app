"""Страницы приложения и управление профилем."""

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from extensions import db
from models import Run

main_bp = Blueprint('main', __name__)


@main_bp.route('/')
def index():
    """Главная страница."""
    return render_template('index.html')


@main_bp.route('/task', methods=['GET'])
@login_required
def task():
    """Страница постановки задачи."""
    return render_template('task.html')


@main_bp.route('/solve', methods=['GET'])
@login_required
def solve():
    """Страница решателя."""
    return render_template('solve.html')


@main_bp.route('/analysis', methods=['GET'])
@login_required
def analysis():
    """Страница анализа чувствительности."""
    return render_template('analysis.html')


@main_bp.route('/sensitivity')
@login_required
def sensitivity_redirect():
    """Перенаправляет со старого адреса анализа на новый."""
    return redirect(url_for('main.analysis'))


@main_bp.route('/compare', methods=['GET'])
@login_required
def compare():
    """Страница сравнения методов."""
    return render_template('compare.html')


@main_bp.route('/about')
def about():
    """Страница об авторе."""
    return render_template('about.html')


@main_bp.route('/profile', methods=['GET'])
@login_required
def profile():
    """Профиль пользователя с историей запусков."""
    runs_count = Run.query.filter_by(user_id=current_user.id).count()
    return render_template('profile.html', runs_count=runs_count)


@main_bp.route('/profile/change-password', methods=['POST'])
@login_required
def change_password():
    """Меняет пароль текущего пользователя."""
    old_password = request.form.get('old_password', '')
    new_password = request.form.get('new_password', '')
    new_password_repeat = request.form.get('new_password_2', '')

    if not current_user.check_password(old_password):
        flash('Неверный текущий пароль', 'password')
    elif len(new_password) < 6:
        flash('Новый пароль должен быть не менее 6 символов', 'password')
    elif new_password != new_password_repeat:
        flash('Пароли не совпадают', 'password')
    else:
        current_user.set_password(new_password)
        db.session.commit()
        flash('Пароль успешно изменён', 'password_success')

    return redirect(url_for('main.profile'))


@main_bp.route('/history')
@login_required
def history_redirect():
    """Перенаправляет со страницы истории на профиль."""
    return redirect(url_for('main.profile'))


@main_bp.route('/history/<int:run_id>', methods=['GET'])
@login_required
def history_detail(run_id):
    """Показывает детали сохранённого запуска.

    Если запуск существует и принадлежит другому пользователю, страница
    недоступна. Несуществующий запуск отдаётся страницей, которая сообщает
    об ошибке при загрузке данных через API.
    """
    run = db.session.get(Run, run_id)
    if run is not None and run.user_id != current_user.id:
        abort(404)
    return render_template('history_detail.html')
