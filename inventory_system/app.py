from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps
from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect

# Load environment variables from .env file
basedir = os.path.abspath(os.path.dirname(__file__))
env_path = os.path.join(basedir, '.env')
load_dotenv(env_path, override=True)

app = Flask(__name__)

# Security Configuration
SECRET_KEY = os.getenv('SECRET_KEY')
if not SECRET_KEY:
    if os.getenv('DEBUG', 'False').lower() == 'true':
        SECRET_KEY = 'dev_secret_key'
        print("WARNING: Using development secret key. Set SECRET_KEY in .env for production.")
    else:
        # In production, this is a fatal error
        app.logger.error("FATAL: SECRET_KEY not found in environment!")
        raise RuntimeError("SECRET_KEY not set in environment. Production requires a secure secret key.")

app.secret_key = SECRET_KEY
DB_NAME = os.getenv('DATABASE_URL', 'inventory.db')
DEBUG_MODE = os.getenv('DEBUG', 'False').lower() == 'true'

# Initialize CSRF Protection
csrf = CSRFProtect(app)

# Production-only Security Settings
if not DEBUG_MODE:
    app.config.update(
        SESSION_COOKIE_SECURE=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
    )
    # Configure Logging
    if not os.path.exists('logs'):
        os.makedirs('logs')
    file_handler = RotatingFileHandler('logs/inventory.log', maxBytes=10240, backupCount=10)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s %(levelname)s: %(message)s [in %(pathname)s:%(lineno)d]'
    ))
    file_handler.setLevel(logging.INFO)
    app.logger.addHandler(file_handler)
    app.logger.setLevel(logging.INFO)
    app.logger.info('Inventory System startup')

# --- Error Handlers ---
@app.errorhandler(404)
def not_found_error(error):
    return render_template('404.html'), 404

@app.errorhandler(500)
def internal_error(error):
    db_name = os.getenv('DATABASE_URL', 'inventory.db')
    # Connect to DB is not needed here as we just show the page
    return render_template('500.html'), 500

# --- Database Setup ---
def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Create Tables
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'admin'
        )
    ''')
    
    # Migration: Check if role column exists (for existing DBs)
    cursor.execute("PRAGMA table_info(users)")
    columns = [column[1] for column in cursor.fetchall()]
    if 'role' not in columns:
        cursor.execute("ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'admin'")
        print("Migrated: Added 'role' column to users table.")

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            quantity INTEGER NOT NULL,
            category TEXT NOT NULL
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_price REAL NOT NULL,
            date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products (id)
        )
    ''')
    
    # Add default admin user if not exists
    admin = cursor.execute('SELECT * FROM users WHERE username = ?', ('admin',)).fetchone()
    if not admin:
        admin_pass = generate_password_hash('admin123')
        cursor.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)', ('admin', admin_pass, 'admin'))
    
    # Add default cashier user if not exists
    cashier = cursor.execute('SELECT * FROM users WHERE username = ?', ('cashier',)).fetchone()
    if not cashier:
        cashier_pass = generate_password_hash('cashier123')
        cursor.execute('INSERT INTO users (username, password, role) VALUES (?, ?, ?)', ('cashier', cashier_pass, 'cashier'))
    
    conn.commit()
    conn.close()
    print("Database initialized/updated.")

# --- RBAC Decorators ---
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('role') != 'admin':
            flash("Access denied. Admin privileges required.", "error")
            return redirect(url_for('sales')) # Cashiers restricted to POS
        return f(*args, **kwargs)
    return decorated_function

# --- Routes ---

@app.route('/')
@admin_required
def dashboard():
    conn = get_db_connection()
    products_count = conn.execute('SELECT COUNT(*) FROM products').fetchone()[0]
    # Accurate Sales Today (using local server date)
    today_str = datetime.now().strftime('%Y-%m-%d')
    total_sales_today = conn.execute("SELECT SUM(total_price) FROM sales WHERE date(date) = ?", (today_str,)).fetchone()[0] or 0.0
    low_stock_items = conn.execute('SELECT * FROM products WHERE quantity <= 5').fetchall()
    # Sales data for Chart.js (Last 7 days)
    sales_chart_data = conn.execute('''
        SELECT date(date) as sale_date, SUM(total_price) as daily_total
        FROM sales 
        WHERE date >= date('now', '-7 days')
        GROUP BY sale_date 
        ORDER BY sale_date ASC
    ''').fetchall()
    
    conn.close()
    return render_template('dashboard.html', 
                           products_count=products_count, 
                           total_sales_today=total_sales_today,
                           low_stock_items=low_stock_items,
                           sales_chart_data=sales_chart_data)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            flash(f"Welcome back, {username}! Role: {user['role'].capitalize()}", "success")
            if user['role'] == 'admin':
                return redirect(url_for('dashboard'))
            else:
                return redirect(url_for('sales'))
        else:
            flash("Invalid username or password.", "error")
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for('login'))

# --- Product Management ---

@app.route('/products', methods=['GET', 'POST'])
@admin_required
def products():
    conn = get_db_connection()
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        quantity = int(request.form['quantity'])
        category = request.form['category']
        
        conn.execute('INSERT INTO products (name, price, quantity, category) VALUES (?, ?, ?, ?)',
                     (name, price, quantity, category))
        conn.commit()
        flash(f"Product '{name}' added successfully!", "success")
        return redirect(url_for('products'))
    
    query = request.args.get('search', '')
    if query:
        products = conn.execute('SELECT * FROM products WHERE name LIKE ? OR category LIKE ?', 
                                ('%' + query + '%', '%' + query + '%')).fetchall()
    else:
        products = conn.execute('SELECT * FROM products').fetchall()
    
    conn.close()
    return render_template('products.html', products=products, search_query=query)

@app.route('/products/edit/<int:id>', methods=['GET', 'POST'])
@admin_required
def edit_product(id):
    conn = get_db_connection()
    product = conn.execute('SELECT * FROM products WHERE id = ?', (id,)).fetchone()
    
    if request.method == 'POST':
        name = request.form['name']
        price = float(request.form['price'])
        quantity = int(request.form['quantity'])
        category = request.form['category']
        
        conn.execute('UPDATE products SET name = ?, price = ?, quantity = ?, category = ? WHERE id = ?',
                     (name, price, quantity, category, id))
        conn.commit()
        conn.close()
        flash(f"Product '{name}' updated!", "success")
        return redirect(url_for('products'))
    
    conn.close()
    return render_template('edit_product.html', product=product)

@app.route('/products/delete/<int:id>', methods=['POST'])
@admin_required
def delete_product(id):
    conn = get_db_connection()
    conn.execute('DELETE FROM products WHERE id = ?', (id,))
    conn.commit()
    conn.close()
    flash("Product deleted successfully.", "info")
    return redirect(url_for('products'))

# --- Sales System ---

@app.route('/sales', methods=['GET', 'POST'])
@login_required
def sales():
    conn = get_db_connection()
    if request.method == 'POST':
        product_id = int(request.form['product_id'])
        quantity = int(request.form['quantity'])
        
        # Get product price and current stock
        product = conn.execute('SELECT * FROM products WHERE id = ?', (product_id,)).fetchone()
        
        if product:
            if product['quantity'] >= quantity:
                total_price = product['price'] * quantity
                
                # Record sale
                conn.execute('INSERT INTO sales (product_id, quantity, total_price) VALUES (?, ?, ?)',
                             (product_id, quantity, total_price))
                
                # Update stock
                conn.execute('UPDATE products SET quantity = quantity - ? WHERE id = ?',
                             (quantity, product_id))
                
                conn.commit()
                flash(f"Sale recorded! Total: E{total_price:.2f}", "success")
            else:
                flash(f"Insufficient stock for {product['name']}. Available: {product['quantity']}", "error")
        else:
            flash("Product not found.", "error")
            
        return redirect(url_for('sales'))

    products = conn.execute('SELECT * FROM products WHERE quantity > 0').fetchall()
    recent_sales = conn.execute('''
        SELECT s.*, p.name as product_name 
        FROM sales s 
        JOIN products p ON s.product_id = p.id 
        ORDER BY s.date DESC LIMIT 10
    ''').fetchall()
    conn.close()
    return render_template('sales.html', products=products, recent_sales=recent_sales)

# --- Dashboard & Reports ---

@app.route('/reports')
@admin_required
def reports():
    conn = get_db_connection()
    
    # Daily Sales for the last 7 days
    daily_sales = conn.execute('''
        SELECT date(date) as sale_date, SUM(total_price) as total_revenue, COUNT(*) as transaction_count
        FROM sales 
        GROUP BY sale_date 
        ORDER BY sale_date DESC 
        LIMIT 7
    ''').fetchall()
    
    # Best Selling Products
    best_sellers = conn.execute('''
        SELECT p.name, SUM(s.quantity) as total_qty, SUM(s.total_price) as total_revenue
        FROM sales s
        JOIN products p ON s.product_id = p.id
        GROUP BY p.id
        ORDER BY total_qty DESC
        LIMIT 5
    ''').fetchall()
    
    # Category Distribution
    category_sales = conn.execute('''
        SELECT p.category, SUM(s.total_price) as total_revenue
        FROM sales s
        JOIN products p ON s.product_id = p.id
        GROUP BY p.category
    ''').fetchall()
    
    conn.close()
    return render_template('reports.html', daily_sales=daily_sales, best_sellers=best_sellers, category_sales=category_sales)

if __name__ == '__main__':
    with app.app_context():
        init_db()
    app.run(debug=DEBUG_MODE)
