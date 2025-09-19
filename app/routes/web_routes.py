from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user

from app import db
from app.models import User
from app.routes.api_routes import get_dashboard_data_logic, get_log_content_logic

web_bp = Blueprint('web', __name__)


@web_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('web.dashboard'))
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = db.session.scalar(db.select(User).where(User.username == username))
        if user is None or not user.check_password(password):
            flash('Invalid username or password', 'danger')
            return redirect(url_for('web.login'))
        login_user(user)
        return redirect(url_for('web.dashboard'))
    return render_template('login.html')


@web_bp.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('web.login'))


@web_bp.route('/')
@web_bp.route('/dashboard')
@login_required
def dashboard():
    data = get_dashboard_data_logic(current_user)
    return render_template('dashboard.html', **data)


@web_bp.route('/view/<string:package_id>/<string:device_id>')
@login_required
def view_log(package_id, device_id):
    data, status_code = get_log_content_logic(current_user, package_id, device_id)

    if status_code == 200:
        return render_template('view_log.html', **data)
    else:
        flash(data.get('error', 'Could not retrieve log file.'), 'danger')
        return redirect(url_for('web.dashboard'))
