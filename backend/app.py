import os
from dotenv import load_dotenv
load_dotenv()

from flask import Flask
from flask_cors import CORS
import threading
import time
from routes.pdf_upload import pdf_upload_bp
from routes.email_routes import email_bp
from flask_jwt_extended import JWTManager

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

def cleanup_old_files():
    while True:
        try:
            now = time.time()
            for folder_rel in ['instance/uploads', 'instance/outputs']:
                folder = os.path.join(BASE_DIR, folder_rel)
                if os.path.exists(folder):
                    for filename in os.listdir(folder):
                        filepath = os.path.join(folder, filename)
                        # Delete files older than 1 hour (3600 seconds)
                        if os.path.isfile(filepath) and os.stat(filepath).st_mtime < now - 3600:
                            try:
                                os.remove(filepath)
                            except Exception:
                                pass
        except Exception as e:
            print("Cleanup error:", e)
        time.sleep(3600)  # Check every hour

def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    # 1. Reject files larger than 20MB
    app.config['MAX_CONTENT_LENGTH'] = 20 * 1024 * 1024
    
    # 2. Secure JWT Key
    app.config['JWT_SECRET_KEY'] = os.environ.get('JWT_SECRET_KEY', 'fallback-development-key')
    JWTManager(app)
    
    # 3. Disable JSON key sorting to preserve dictionary insertion order
    setattr(app.json, 'sort_keys', False)
    
    # 4. Start background file cleanup thread
    cleanup_thread = threading.Thread(target=cleanup_old_files, daemon=True)
    cleanup_thread.start()
        
    from routes.auth_routes import auth_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.admin_routes import admin_bp
    
    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/api/dashboard')
    app.register_blueprint(admin_bp, url_prefix='/api/admin')
    app.register_blueprint(pdf_upload_bp, url_prefix='/api/pdf-upload')
    app.register_blueprint(email_bp, url_prefix='/api/email')
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True, use_reloader=False, port=5000)
