from app import app, init_db

# Initialize database if it hasn't been initialized yet
with app.app_context():
    init_db()

if __name__ == "__main__":
    app.run()
