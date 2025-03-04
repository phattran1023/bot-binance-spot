# Để Python hiểu các thư mục là packages

# Ensure data directory is created
import os

# Create necessary data directories
os.makedirs(os.path.dirname(__file__), exist_ok=True)
