# Inventory Management System - Eswatini Shop

A simple, fast, and secure inventory management system designed for tuckshops and small retail businesses in Eswatini.

## Features
- **Admin Authentication**: Secure login system.
- **Dashboard**: Real-time sales today, total products, and low stock alerts.
- **Product Management**: Add, edit, delete, and search products.
- **Point of Sale (POS)**: Record sales with automatic stock updates and price calculation.
- **Reports**: Daily sales revenue and best-selling products.
- **Localized**: Full support for SZL (Emalangeni).

## Installation

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the Application (Development)**:
   ```bash
   python app.py
   ```

3. **Access the System**:
   Open your browser and go to `http://127.0.0.1:5000`

## Production Deployment (Windows)

For a stable production environment, follow these steps:

1.  **Environment Setup**:
    - Copy `.env.example` to `.env`.
    - Set `DEBUG=False`.
    - Generate a secure `SECRET_KEY` (see instructions in `.env.example`).

2.  **Dependencies**:
    - Ensure all packages are installed: `pip install -r requirements.txt`.

3.  **Run with Waitress**:
    - Use the provided production script:
      ```bash
      python run_prod.py
      ```
    - This will start the application using the Waitress WSGI server, which is more robust than the built-in Flask server.

4.  **Logging**:
    - In production mode (`DEBUG=False`), errors and access logs are saved to `logs/inventory.log`.

## Troubleshooting

- **ModuleNotFoundError**: Ensure you have activated your virtual environment and run `pip install -r requirements.txt`.
- **Database Errors**: The system automatically initializes `inventory.db` on first run. If you encounter issues, ensure the application has write permissions to the directory.
- **Secret Key Error**: If `DEBUG=False`, the application will NOT start without a `SECRET_KEY` set in `.env`.

---
&copy; 2026 Eswatini Inventory System. Built for Premium Shop Management.
