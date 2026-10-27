from app import create_app
from extensions import db
from models import User, Run

app = create_app()

def seed():
    with app.app_context():
        # Проверяем, есть ли уже данные, чтобы не дублировать
        if User.query.first():
            print("База уже заполнена.")
            return

        for i in range(3):
            u = User(username=f'user{i}')
            u.set_password(f'password{i}')
            db.session.add(u)
            db.session.flush() # Получаем ID пользователя без коммита всех сразу
            
            r = Run(
                user_id=u.id, 
                method='grid', 
                coeffs_json='{"c1":1, "c2":3}', 
                method_params_json='{"h":10}', 
                trace_json='[]',
                result_F=1400.0
            )
            db.session.add(r)
        
        db.session.commit()
        print("База успешно заполнена 3 пользователями и 3 записями Run.")

if __name__ == "__main__":
    seed()
