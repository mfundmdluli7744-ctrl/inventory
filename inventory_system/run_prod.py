from waitress import serve
from wsgi import app
import os
from dotenv import load_dotenv

load_dotenv()

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"Starting production server on http://0.0.0.0:{port}")
    # Using 4 threads for a small instance, can be adjusted
    serve(app, host="0.0.0.0", port=port, threads=4)
