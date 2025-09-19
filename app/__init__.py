import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from apscheduler.schedulers.background import BackgroundScheduler
from celery import Celery
from flask_migrate import Migrate
from flask_login import LoginManager

from .config import config # Impor dictionary konfigurasi

def make_celery(app):
    celery = Celery(
        app.import_name,
        backend=app.config['CELERY_RESULT_BACKEND'],
        broker=app.config['CELERY_BROKER_URL']
    )
    celery.conf.update(app.config)

    class ContextTask(celery.Task):
        def __call__(self, *args, **kwargs):
            with app.app_context():
                return self.run(*args, **kwargs)

    celery.Task = ContextTask
    return celery

# Inisialisasi ekstensi di luar factory agar bisa diimpor di modul lain
db = SQLAlchemy()
limiter = Limiter(
    key_func=get_remote_address,
    # default_limits akan diambil dari app.config nanti
)
scheduler = BackgroundScheduler(daemon=True)
celery = Celery(__name__)
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = 'web.login' # Rute login akan kita buat di blueprint 'web'


def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get('FLASK_CONFIG', 'default')

    app = Flask(__name__, instance_relative_config=False, template_folder='templates') 
    app.config.from_object(config[config_name])
    config[config_name].init_app(app)

    db.init_app(app)
    limiter.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    
    # Registrasi Blueprint
    API_VERSION_PREFIX = '/api/v2'

    from .routes.log_routes import log_bp
    from .routes.setting_routes import setting_bp
    from .routes.web_routes import web_bp
    from .routes.api_routes import api_bp

    # Daftarkan blueprint API dengan prefix terpusat
    app.register_blueprint(api_bp, url_prefix=API_VERSION_PREFIX)
    app.register_blueprint(log_bp, url_prefix=f'{API_VERSION_PREFIX}/logs')
    app.register_blueprint(setting_bp, url_prefix=f'{API_VERSION_PREFIX}/settings')

    # Daftarkan blueprint web tanpa prefix API
    app.register_blueprint(web_bp)

    # Daftarkan perintah CLI
    from .commands import register_commands
    register_commands(app)

    with app.app_context():
        from .services.setting_service import initialize_app_settings_on_startup
        # initialize_app_settings_on_startup(app) # Dinonaktifkan sementara untuk proses migrasi 

        if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
            if not scheduler.running:
                from .utils.scheduler_tasks import schedule_cleanup_job
                schedule_cleanup_job(app, scheduler) 
                try:
                    scheduler.start()
                    app.logger.info("APScheduler started for log cleanup.")
                except Exception as e: 
                    app.logger.warning(f"APScheduler already running or failed to start: {e}")
        else:
            app.logger.info("APScheduler not started in Flask debug reloader process (or not main process).")

    global celery
    celery = make_celery(app)
            
    app.logger.info(f"Application '{app.name}' created with config '{config_name}'.") 
    return app