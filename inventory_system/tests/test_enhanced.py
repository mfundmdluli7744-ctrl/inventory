import pytest
from app import app, init_db
import os

@pytest.fixture
def client():
    app.config['TESTING'] = True
    app.config['WTF_CSRF_ENABLED'] = True # Enable CSRF for testing
    app.config['SECRET_KEY'] = 'test_secret'
    app.config['DATABASE_URL'] = 'test_enhanced.db'
    
    with app.test_client() as client:
        with app.app_context():
            init_db()
        yield client
    
    if os.path.exists('test_enhanced.db'):
        os.remove('test_enhanced.db')

def test_csrf_protection_on_login(client):
    """Verify that login fails without a CSRF token."""
    response = client.post('/login', data={
        'username': 'admin',
        'password': 'admin123'
    })
    # Should return 400 Bad Request if CSRF is missing
    assert response.status_code == 400

def test_pos_filtering_logic(client):
    """Verify the POS page loads with products."""
    # Login first (mock session)
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'admin'
        sess['role'] = 'admin'
    
    response = client.get('/sales')
    assert response.status_code == 200
    # Check for the search filter input
    assert b'id="product_search"' in response.data
    assert b'oninput="filterProducts()"' in response.data

def test_sales_submission_requires_csrf(client):
    """Verify that recording a sale fails without CSRF."""
    with client.session_transaction() as sess:
        sess['user_id'] = 1
        sess['username'] = 'admin'
        sess['role'] = 'admin'
    
    response = client.post('/sales', data={
        'product_id': 1,
        'quantity': 1
    })
    assert response.status_code == 400
