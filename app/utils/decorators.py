from functools import wraps
from flask import request, jsonify, current_app, g
from app.models import User

def token_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        auth_header = request.headers.get('Authorization')
        if not auth_header or not auth_header.startswith('Bearer '):
            return jsonify({"error": "Unauthorized: Missing or invalid Authorization header"}), 401

        token = auth_header.split(' ')[1]
        user = User.get_by_access_token(token)

        if user is None:
            return jsonify({"error": "Unauthorized: Invalid or expired token"}), 401

        g.current_user = user
        return f(*args, **kwargs)
    return decorated_function