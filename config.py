import os
from pathlib import Path
from dotenv import load_dotenv

# Charger les variables d'environnement depuis .env
load_dotenv()
class Config:
    """Application configuration settings."""
    
    # Base directory
    BASE_DIR = Path(__file__).parent.absolute()
    
    # Database
    DATABASE_PATH = BASE_DIR / 'cin_database.db'
    SQLALCHEMY_DATABASE_URI = f'sqlite:///{DATABASE_PATH}'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Upload settings
    UPLOAD_FOLDER = BASE_DIR / 'static' / 'uploads'
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    
    # Groq API
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY', )
    GROQ_MODEL = 'meta-llama/llama-4-scout-17b-16e-instruct'
    
    # Flask   # 🔐 SECRETS - À mettre dans .env
    GROQ_API_KEY = os.environ.get('GROQ_API_KEY')
    SECRET_KEY = os.environ.get('SECRET_KEY')
    DEBUG = True
    
    @staticmethod
    def init_app(app):
        """Initialize application with config."""
        # Ensure upload folder exists
        Config.UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
