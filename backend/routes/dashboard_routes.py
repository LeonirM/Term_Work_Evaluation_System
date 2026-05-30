from flask import Blueprint, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import history_collection
from bson.objectid import ObjectId

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/history', methods=['GET'])
@jwt_required()
def get_history():
    user_id = get_jwt_identity()
    history_cursor = history_collection.find({'user_id': user_id}).sort('created_at', -1)
    
    history_list = []
    for record in history_cursor:
        record['_id'] = str(record['_id'])
        history_list.append(record)
        
    return jsonify({'history': history_list}), 200

@dashboard_bp.route('/history/<history_id>', methods=['DELETE'])
@jwt_required()
def delete_history(history_id):
    user_id = get_jwt_identity()
    
    try:
        result = history_collection.delete_one({
            '_id': ObjectId(history_id),
            'user_id': user_id
        })
        
        if result.deleted_count == 1:
            return jsonify({'message': 'History record deleted'}), 200
        else:
            return jsonify({'error': 'Record not found or not authorized'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@dashboard_bp.route('/stats', methods=['GET'])
@jwt_required()
def get_stats():
    user_id = get_jwt_identity()
    
    total_conversions = history_collection.count_documents({'user_id': user_id})
    recent_conversions = history_collection.find({'user_id': user_id}).sort('created_at', -1).limit(5)
    
    recent_list = []
    for record in recent_conversions:
        record['_id'] = str(record['_id'])
        recent_list.append(record)
        
    return jsonify({
        'total_conversions': total_conversions,
        'recent_conversions': recent_list
    }), 200
