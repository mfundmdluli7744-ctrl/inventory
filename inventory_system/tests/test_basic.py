import unittest
import os
import sys

# Add parent directory to path to import app
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from app import app, init_db

class BasicTests(unittest.TestCase):

    def setUp(self):
        # Setup test configuration
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        app.config['DEBUG'] = False
        app.config['SECRET_KEY'] = 'test_secret'
        # Use a temporary database for testing
        app.config['DATABASE_URL'] = 'test_inventory.db'
        self.app = app.test_client()
        
        with app.app_context():
            init_db()

    def tearDown(self):
        # Remove the test database
        if os.path.exists('test_inventory.db'):
            os.remove('test_inventory.db')

    def test_login_page_loads(self):
        response = self.app.get('/login', follow_redirects=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Login', response.data)

    def test_404_page(self):
        response = self.app.get('/this-page-does-not-exist')
        self.assertEqual(response.status_code, 404)
        self.assertIn(b'Page Not Found', response.data)

    def test_unauthorized_access_redirects(self):
        response = self.app.get('/', follow_redirects=False)
        self.assertEqual(response.status_code, 302) # Should redirect to login

    def test_admin_required_decorator(self):
        # Create a session without admin role
        with self.app.session_transaction() as sess:
            sess['user_id'] = 2
            sess['username'] = 'cashier'
            sess['role'] = 'cashier'
        
        response = self.app.get('/reports', follow_redirects=True)
        self.assertIn(b'Access denied', response.data)

if __name__ == "__main__":
    unittest.main()
