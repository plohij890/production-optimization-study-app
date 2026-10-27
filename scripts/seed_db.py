"""Заполняет базу демонстрационными пользователями и запусками."""

from app import create_app
from extensions import db
from models import Run, User
from solver.simplex import solve_simplex
from solver.utils import parse_coeffs

DEMO_COEFFS = {"c1": 1, "c2": 3}
DEMO_USERS = 3


def seed():
    """Создаёт демонстрационных пользователей с реальными результатами расчёта."""
    app = create_app()
    with app.app_context():
        if User.query.first():
            print("База уже заполнена.")
            return

        coeffs = parse_coeffs(DEMO_COEFFS)
        result = solve_simplex(coeffs)

        for index in range(DEMO_USERS):
            user = User(username=f'user{index}')
            user.set_password(f'password{index}')
            db.session.add(user)
            db.session.flush()

            run = Run(
                user_id=user.id,
                method='simplex',
                result_x1=result['best_point'][0],
                result_x2=result['best_point'][1],
                result_F=result['best_value'],
                evaluations=result['evaluations'],
                time_ms=result['time_ms'],
                iterations=result['iterations'],
            )
            run.set_coeffs(coeffs)
            run.set_params({})
            run.set_trace(result['trace'])
            db.session.add(run)

        db.session.commit()
        print(f"База заполнена: {DEMO_USERS} пользователя и {DEMO_USERS} запуска.")


if __name__ == "__main__":
    seed()
