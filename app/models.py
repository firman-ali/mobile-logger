from . import db, login_manager
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import datetime
import secrets

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), unique=True, index=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    is_admin = db.Column(db.Boolean, default=False, nullable=False)
    access_token = db.Column(db.String(128), unique=True, index=True, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Hubungan one-to-many ke PackageAccess
    accessible_packages = db.relationship('PackageAccess', backref='user', lazy='dynamic', cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def generate_access_token(self):
        self.access_token = secrets.token_hex(64)
        return self.access_token

    @staticmethod
    def get_by_access_token(token):
        return User.query.filter_by(access_token=token).first()

    def can_access(self, package_id):
        if self.is_admin:
            return True
        return self.accessible_packages.filter_by(package_id=package_id).first() is not None

    def __repr__(self):
        return f'<User {self.username}>'

class PackageAccess(db.Model):
    __tablename__ = 'package_access'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    package_id = db.Column(db.String(150), nullable=False, index=True)

    __table_args__ = (db.UniqueConstraint('user_id', 'package_id', name='uq_user_package'),)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class AppSetting(db.Model):
    __tablename__ = 'app_settings'
    key = db.Column(db.String(50), primary_key=True)
    value = db.Column(db.String(255), nullable=False)

    def __repr__(self):
        return f'<AppSetting {self.key}={self.value}>'

class DeviceLogFile(db.Model):
    __tablename__ = 'device_log_files'
    id = db.Column(db.Integer, primary_key=True)
    package_id = db.Column(db.String(150), nullable=False, index=True) # ID Paket Aplikasi
    device_id = db.Column(db.String(100), nullable=False, index=True)
    server_filename = db.Column(db.String(300), nullable=False) # Hanya nama file (misal, device_id.log)
    last_processed_entry_timestamp = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    # Constraint unik untuk kombinasi package_id dan device_id
    __table_args__ = (db.UniqueConstraint('package_id', 'device_id', name='uq_package_device'),)

    def __repr__(self):
        return f'<DeviceLogFile package:{self.package_id} device:{self.device_id} file:{self.server_filename}>'