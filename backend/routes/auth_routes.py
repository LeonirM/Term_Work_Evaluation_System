import os
import sys

# Ensure backend root directory is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
from flask_bcrypt import Bcrypt
try:
    from models import users_collection
except ImportError:
    from backend.models import users_collection
from bson.objectid import ObjectId
from datetime import timedelta

auth_bp = Blueprint('auth', __name__)
bcrypt = Bcrypt()

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.json
    if not data or not data.get('email') or not data.get('password') or not data.get('name'):
        return jsonify({'error': 'Missing required fields'}), 400

    email = data.get('email').lower()
    if users_collection.find_one({'email': email}):
        return jsonify({'error': 'User already exists'}), 400

    hashed_password = bcrypt.generate_password_hash(data.get('password')).decode('utf-8')
    
    new_user = {
        'name': data.get('name'),
        'email': email,
        'password': hashed_password,
        'role': 'user'
    }
    
    result = users_collection.insert_one(new_user)
    
    return jsonify({
        'message': 'User registered successfully',
        'user_id': str(result.inserted_id)
    }), 201

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.json
    if not data or not data.get('email') or not data.get('password'):
        return jsonify({'error': 'Missing email or password'}), 400

    email = data.get('email').lower()
    user = users_collection.find_one({'email': email})

    if not user or not bcrypt.check_password_hash(user['password'], data.get('password')):
        return jsonify({'error': 'Invalid email or password'}), 401

    access_token = create_access_token(
        identity=str(user['_id']), 
        expires_delta=timedelta(days=7)
    )
    
    return jsonify({
        'message': 'Login successful',
        'access_token': access_token,
        'user': {
            'id': str(user['_id']),
            'name': user['name'],
            'email': user['email'],
            'role': user.get('role', 'user')
        }
    }), 200

@auth_bp.route('/me', methods=['GET'])
@jwt_required()
def get_current_user():
    user_id = get_jwt_identity()
    try:
        user = users_collection.find_one({'_id': ObjectId(user_id)}, {'password': 0})
    except Exception:
        return jsonify({'error': 'Invalid user token'}), 401
    
    if not user:
        return jsonify({'error': 'User not found'}), 404
        
    user['_id'] = str(user['_id'])
    return jsonify({'user': user}), 200
