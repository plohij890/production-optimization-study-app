import pytest
from models import User

def test_register_success(client):
    res = client.post('/auth/register', data={'username': 'newuser', 'password': 'password'}, follow_redirects=True)
    assert res.status_code == 200
    assert User.query.filter_by(username='newuser').first() is not None

def test_register_duplicate_username(client):
    client.post('/auth/register', data={'username': 'user1', 'password': 'password'})
    res = client.post('/auth/register', data={'username': 'user1', 'password': 'password'})
    assert res.status_code == 302 # Редирект обратно на register

def test_register_short_password(client):
    res = client.post('/auth/register', data={'username': 'user2', 'password': '123'})
    assert res.status_code == 302
    assert User.query.filter_by(username='user2').first() is None

def test_login_success(client, app):
    with app.app_context():
        u = User(username='loginuser')
        u.set_password('pass123')
        from extensions import db
        db.session.add(u)
        db.session.commit()
    res = client.post('/auth/login', data={'username': 'loginuser', 'password': 'pass123'}, follow_redirects=True)
    assert res.status_code == 200

def test_login_wrong_password(client, app):
    with app.app_context():
        u = User(username='baduser')
        u.set_password('pass123')
        from extensions import db
        db.session.add(u)
        db.session.commit()
    res = client.post('/auth/login', data={'username': 'baduser', 'password': 'wrong'})
    assert res.status_code == 200 # Остались на странице login

def test_logout(auth_client):
    res = auth_client.post('/auth/logout', follow_redirects=True)
    assert res.status_code == 200

def test_profile_requires_login(client):
    res = client.get('/auth/profile')
    assert res.status_code == 302

def test_profile_authenticated(auth_client):
    res = auth_client.get('/auth/profile')
    assert res.status_code == 200
    assert b'testuser' in res.data
