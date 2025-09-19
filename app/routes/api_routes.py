from flask import Blueprint, jsonify, request, g
from sqlalchemy import select

from app import db
from app.models import DeviceLogFile, PackageAccess, User
from app.services import log_service
from app.utils.decorators import token_required

api_bp = Blueprint('api', __name__)


@api_bp.route('/login', methods=['POST'])
def api_login():
    """
    Authenticates a user and returns an access token.
    The token is generated once upon first API login if it doesn't exist,
    otherwise the existing token is returned.
    """
    data = request.get_json()
    if not data or not data.get('username') or not data.get('password'):
        return jsonify({"error": "Missing username or password"}), 400

    username = data.get('username')
    password = data.get('password')

    user = db.session.scalar(db.select(User).where(User.username == username))

    if user is None or not user.check_password(password):
        return jsonify({"error": "Invalid username or password"}), 401

    # Return existing token, or generate one if it doesn't exist.
    if not user.access_token:
        user.generate_access_token()
        db.session.commit()

    return jsonify({"access_token": user.access_token, "token_type": "bearer"})


def get_dashboard_data_logic(user):
    if user.is_admin:
        stmt = select(DeviceLogFile.package_id).distinct()
        package_ids = db.session.execute(stmt).scalars().all()
        packages = [{'package_id': pid} for pid in package_ids]
    else:
        package_accesses = user.accessible_packages.all()
        packages = [{'package_id': p.package_id} for p in package_accesses]
        package_ids = [p['package_id'] for p in packages]

    # Get all relevant log files in one query
    device_logs_q = []
    if package_ids:
        device_logs_q = db.session.scalars(
            select(DeviceLogFile)
            .filter(DeviceLogFile.package_id.in_(package_ids))
            .order_by(DeviceLogFile.updated_at.desc())
        ).all()

    # Group log files for different consumers (template vs. JSON API)
    device_logs_for_template = {pid: [] for pid in package_ids}
    for log in device_logs_q:
        device_logs_for_template[log.package_id].append(log)

    device_logs_for_json = {pid: [] for pid in package_ids}
    for log in device_logs_q:
        device_logs_for_json[log.package_id].append({
            'device_id': log.device_id,
            'package_id': log.package_id,
            'updated_at': log.updated_at.isoformat(),
            'created_at': log.created_at.isoformat(),
        })

    # The object created here is not JSON serializable, so we convert it to a dictionary
    packages_for_template = [type('Package', (object,), {'package_id': p['package_id']}) for p in packages]

    return {
        'packages': packages_for_template,
        'device_logs': device_logs_for_template, # For web template
        'is_admin': user.is_admin,
        'packages_json': packages, # For JSON API
        'device_logs_json': device_logs_for_json # For JSON API
    }


def get_log_content_logic(user, package_id, device_id):
    if not user.can_access(package_id):
        return {'error': 'You do not have permission to access this package.'}, 403

    data, status_code = log_service.get_log_file_content(package_id, device_id)

    if status_code == 200:
        directory, filename = data
        try:
            with open(f"{directory}/{filename}", 'r', encoding='utf-8') as f:
                log_content = f.read()
            return {
                'package_id': package_id,
                'device_id': device_id,
                'log_content': log_content
            }, 200
        except FileNotFoundError:
            return {'error': 'Log file not found on disk.'}, 404
    else:
        return data, status_code


@api_bp.route('/dashboard', methods=['GET'])
@token_required
def dashboard_data():
    data = get_dashboard_data_logic(g.current_user)
    # We only need to pass the JSON serializable data to the API
    return jsonify({
        'packages': data['packages_json'],
        'device_logs': data['device_logs_json'],
        'is_admin': data['is_admin']
    })


@api_bp.route('/logs/<string:package_id>/<string:device_id>', methods=['GET'])
@token_required
def get_log_content(package_id, device_id):
    data, status_code = get_log_content_logic(g.current_user, package_id, device_id)
    return jsonify(data), status_code
