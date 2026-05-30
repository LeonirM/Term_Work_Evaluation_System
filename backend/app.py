import os
from dotenv import load_dotenv
load_dotenv()

from flask import Flask
from flask_cors import CORS
from routes.pdf_upload import pdf_upload_bp
from routes.email_routes import email_bp
from flask_jwt_extended import JWTManager

def create_app():
    app = Flask(__name__)
    CORS(app, resources={r"/api/*": {"origins": "*"}})
    
    app.config['JWT_SECRET_KEY'] = 'your-super-secret-jwt-key'  # Change this in production
    jwt = JWTManager(app)
        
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
    app.run(debug=True, port=5000)
