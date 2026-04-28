import os
import sys

# Fix import path so Python can find 'utils', 'blueprints', etc.
sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))

from app import app   # This imports the 'app' created by create_app()

if __name__ == "__main__":
    app.run()