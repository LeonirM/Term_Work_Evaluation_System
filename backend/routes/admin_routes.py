import os
import sys

# Ensure backend root directory is in sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from functools import wraps
try:
    from models import users_collection, history_collection
except ImportError:
    from backend.models import users_collection, history_collection
from bson.objectid import ObjectId

admin_bp = Blueprint('admin', __name__)

def admin_required():
    def wrapper(fn):
        @wraps(fn)
        @jwt_required()
        def decorator(*args, **kwargs):
            user_id = get_jwt_identity()
            try:
                user = users_collection.find_one({'_id': ObjectId(user_id)})
            except Exception:
                return jsonify({'error': 'Invalid admin credentials'}), 401
            
            if not user or user.get('role') != 'super_admin':
                return jsonify({'error': 'Admin access required'}), 403
                
            return fn(*args, **kwargs)
        return decorator
    return wrapper

@admin_bp.route('/stats', methods=['GET'])
@admin_required()
def get_admin_stats():
    try:
        total_users = users_collection.count_documents({})
        total_conversions = history_collection.count_documents({})
        
        pdf_count = history_collection.count_documents({'conversion_type': 'PDF to Excel'})
        excel_count = history_collection.count_documents({'conversion_type': 'Excel to Excel'})
        excel_to_pdf_count = history_collection.count_documents({'conversion_type': 'Excel to PDF'})
        
        return jsonify({
            'total_users': total_users,
            'total_conversions': total_conversions,
            'active_users': total_users,
            'pdf_count': pdf_count,
            'excel_count': excel_count,
            'excel_to_pdf_count': excel_to_pdf_count
        }), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve stats: {str(e)}'}), 500

@admin_bp.route('/users', methods=['GET'])
@admin_required()
def get_all_users():
    try:
        users_cursor = users_collection.find({}, {'password': 0})
        users_list = []
        for user in users_cursor:
            user['_id'] = str(user['_id'])
            users_list.append(user)
        
        return jsonify({'users': users_list}), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve users: {str(e)}'}), 500

@admin_bp.route('/users/<user_id>', methods=['DELETE'])
@admin_required()
def delete_user(user_id):
    try:
        try:
            oid = ObjectId(user_id)
        except Exception:
            return jsonify({'error': 'Invalid user ID format'}), 400

        result = users_collection.delete_one({'_id': oid})
        
        if result.deleted_count == 0:
            return jsonify({'error': 'User not found'}), 404
            
        history_collection.delete_many({'user_id': user_id})
        
        return jsonify({'message': 'User and their history deleted successfully'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@admin_bp.route('/history', methods=['GET'])
@admin_required()
def get_all_history():
    try:
        history_cursor = history_collection.find().sort('created_at', -1).limit(100)
        
        history_list = []
        for item in history_cursor:
            item['_id'] = str(item['_id'])
            
            if item.get('user_id'):
                try:
                    user = users_collection.find_one({'_id': ObjectId(item['user_id'])})
                    item['user_name'] = user['name'] if user else 'Unknown User'
                except Exception:
                    item['user_name'] = 'Unknown User'
            else:
                item['user_name'] = 'Guest'
                
            history_list.append(item)
            
        return jsonify({'history': history_list}), 200
    except Exception as e:
        return jsonify({'error': f'Failed to retrieve history: {str(e)}'}), 500
