import pytest
from app import create_app
from extensions import db
from models import User, Run

@pytest.fixture
def app():
    app = create_app()
    app.config.update({
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:"
    })
    with app.app_context():
        db.create_all()
        yield app
        db.drop_all()

@pytest.fixture
def client(app):
    return app.test_client()

def test_user_creation(app):
    u = User(username='tester')
    u.set_password('pass123')
    db.session.add(u)
    db.session.commit()
    user = User.query.filter_by(username='tester').first()
    assert user is not None
    assert user.check_password('pass123')

def test_run_creation(app):
    u = User(username='u1')
    u.set_password('p')
    db.session.add(u)
    db.session.commit()
    
    r = Run(user_id=u.id, method='grid', coeffs_json='{}', method_params_json='{}', trace_json='{}')
    db.session.add(r)
    db.session.commit()
    assert Run.query.count() == 1

def test_run_cascade_delete(app):
    u = User(username='u2')
    u.set_password('temp')
    db.session.add(u)
    db.session.commit()
    r = Run(user_id=u.id, method='grid', coeffs_json='{}', method_params_json='{}', trace_json='{}')
    db.session.add(r)
    db.session.commit()
    db.session.delete(u)
    db.session.commit()
    assert Run.query.count() == 0

def test_run_json_roundtrip(app):
    r = Run(user_id=1, method='hooke', coeffs_json='{}', method_params_json='{}', trace_json='{}')
    r.set_coeffs({'c1': 1})
    assert r.get_coeffs() == {'c1': 1}
