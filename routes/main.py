from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from extensions import db

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    return render_template('index.html')

@main_bp.route('/task', methods=['GET'])
@login_required
def task():
    return render_template('task.html')

@main_bp.route('/solve', methods=['GET'])
@login_required
def solve():
    return render_template('solve.html')

@main_bp.route('/analysis', methods=['GET'])
@login_required
def analysis():
    return render_template('analysis.html')

@main_bp.route('/sensitivity')
@login_required
def sensitivity_redirect():
    # Обратная совместимость: старый адрес ведёт на новый.
    return redirect(url_for('main.analysis'))

@main_bp.route('/compare', methods=['GET'])
@login_required
def compare():
    return render_template('compare.html')

@main_bp.route('/about')
def about():
    return render_template('about.html')

@main_bp.route('/profile', methods=['GET'])
@login_required
def profile():
    from models import Run
    runs_count = Run.query.filter_by(user_id=current_user.id).count()
    return render_template('profile.html', runs_count=runs_count)

@main_bp.route('/profile/change-password', methods=['POST'])
@login_required
def change_password():
    old = request.form.get('old_password', '')
    new = request.form.get('new_password', '')
    new2 = request.form.get('new_password_2', '')

    if not current_user.check_password(old):
        flash('Неверный текущий пароль', 'password')
        return redirect(url_for('main.profile'))
    if len(new) < 6:
        flash('Новый пароль должен быть не менее 6 символов', 'password')
        return redirect(url_for('main.profile'))
    if new != new2:
        flash('Пароли не совпадают', 'password')
        return redirect(url_for('main.profile'))

    current_user.set_password(new)
    db.session.commit()
    flash('Пароль успешно изменён', 'password_success')
    return redirect(url_for('main.profile'))

@main_bp.route('/history')
@login_required
def history_redirect():
    return redirect(url_for('main.profile'))

@main_bp.route('/history/<int:run_id>', methods=['GET'])
@login_required
def history_detail(run_id):
    return render_template('history_detail.html')
