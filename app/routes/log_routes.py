from flask import Blueprint, request, jsonify, current_app, send_from_directory, g
from ..utils.decorators import token_required
from ..services import log_service # Impor dari services package
from .. import limiter # Impor limiter yang sudah diinisialisasi di app/__init__.py

log_bp = Blueprint('logs', __name__)

@log_bp.route('/upload', methods=['POST'])
@token_required
@limiter.limit(lambda: current_app.config.get("RATELIMIT_UPLOAD_LOG", "30 per minute")) # Gunakan config untuk limit
def upload_log():
    package_id = request.form.get('package_id')
    device_id = request.form.get('device_id')

    if not g.current_user.can_access(package_id):
        return jsonify({"error": "Forbidden: You do not have access to this package"}), 403
    
    if 'log_file' not in request.files:
        return jsonify({"error": "No log_file part in the request"}), 400
    client_log_file = request.files['log_file']
    
    # Panggil service layer yang sekarang menangani file dan menjadwalkan tugas
    response_data, status_code = log_service.process_log_upload(package_id, device_id, client_log_file)
    
    # Service akan mengembalikan status 202 jika berhasil dijadwalkan
    return jsonify(response_data), status_code

@log_bp.route('/metadata', methods=['GET'])
@token_required
def get_metadata_all():
    """Mengambil semua metadata log."""
    if not g.current_user.is_admin:
        return jsonify({"error": "Forbidden: Administrator access required"}), 403
    response_data, status_code = log_service.get_all_logs_metadata()
    return jsonify(response_data), status_code
    
@log_bp.route('/metadata/<string:package_id>', methods=['GET'])
@token_required
def get_metadata_by_package(package_id):
    """Mengambil metadata log untuk package_id tertentu."""
    if not g.current_user.can_access(package_id):
        return jsonify({"error": "Forbidden: You do not have access to this package"}), 403
    response_data, status_code = log_service.get_logs_metadata_for_package(package_id)
    return jsonify(response_data), status_code

@log_bp.route('/view/<string:package_id>/<string:device_id>', methods=['GET'])
@token_required
def view_specific_log(package_id, device_id):
    if not g.current_user.can_access(package_id):
        return jsonify({"error": "Forbidden: You do not have access to this package"}), 403
        
    data, status_code = log_service.get_log_file_content(package_id, device_id)
    
    # Cek apakah data adalah tuple (kasus sukses)
    if status_code == 200 and isinstance(data, tuple):
        directory, filename = data
        try:
            return send_from_directory(
                directory,
                filename,
                as_attachment=False,
                mimetype='text/plain'
            )
        except Exception as e:
            current_app.logger.error(f"Error sending file {filename} from {directory}: {e}", exc_info=True)
            return jsonify({"error": f"Could not send file: {str(e)}"}), 500
    else:
        # Kasus error, data adalah dict
        return jsonify(data), status_code