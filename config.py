import os

# Base directory (root project folder)
BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Upload folder path
UPLOAD_FOLDER = os.path.join(BASE_DIR, 'static', 'uploads')

# Database path
DATABASE_PATH = os.path.join(BASE_DIR, 'database.db')

# Allowed file extensions
ALLOWED_EXTENSIONS = {'pdf', 'docx'}

# Secret key for Flask session
SECRET_KEY = "super_secret_resume_key_123"

# Ensure upload folder exists
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)