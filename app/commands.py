import click
from app import db
from app.models import User, PackageAccess, AppSetting
import secrets

def register_commands(app):
    @app.cli.group()
    def user():
        """Perintah manajemen pengguna."""
        pass

    @user.command("create")
    @click.argument("username")
    @click.argument("password")
    @click.option('--admin', is_flag=True, help='Jadikan pengguna sebagai admin.')
    def create_user(username, password, admin):
        """Membuat pengguna baru, dengan opsi admin."""
        if User.query.filter_by(username=username).first():
            print(f"Error: User '{username}' already exists.")
            return
        
        new_user = User(username=username, is_admin=admin)
        new_user.set_password(password)
        new_user.generate_access_token() # Langsung generate token saat dibuat
        db.session.add(new_user)
        db.session.commit()
        
        if admin:
            print(f"Admin user '{username}' created successfully.")
        else:
            print(f"User '{username}' created successfully.")
        print(f"Access Token: {new_user.access_token}")

    @user.command("generate-token")
    @click.argument("username")
    def generate_token(username):
        """Membuat atau menampilkan access token untuk pengguna."""
        user_obj = User.query.filter_by(username=username).first()
        if not user_obj:
            print(f"Error: User '{username}' not found.")
            return
        
        # Generate token baru dan simpan
        token = user_obj.generate_access_token()
        db.session.commit()
        
        print(f"Access token for user '{username}':")
        print(token)

    @app.cli.group()
    def package():
        """Perintah manajemen akses paket."""
        pass

    @package.command("grant")
    @click.argument("username")
    @click.argument("package_id")
    def grant_access(username, package_id):
        """Memberikan akses paket ke pengguna."""
        user_obj = User.query.filter_by(username=username).first()
        if not user_obj:
            print(f"Error: User '{username}' not found.")
            return
        
        if user_obj.is_admin:
            print(f"User '{username}' is an admin and already has access to all packages.")
            return

        if user_obj.can_access(package_id):
            print(f"User '{username}' already has access to package '{package_id}'.")
            return

        access = PackageAccess(user_id=user_obj.id, package_id=package_id)
        db.session.add(access)
        db.session.commit()
        print(f"Access to package '{package_id}' granted for user '{username}'.")

    @package.command("revoke")
    @click.argument("username")
    @click.argument("package_id")
    def revoke_access(username, package_id):
        """Mencabut akses paket dari pengguna."""
        user_obj = User.query.filter_by(username=username).first()
        if not user_obj:
            print(f"Error: User '{username}' not found.")
            return

        access = user_obj.accessible_packages.filter_by(package_id=package_id).first()
        if not access:
            print(f"User '{username}' does not have access to package '{package_id}'.")
            return

        db.session.delete(access)
        db.session.commit()
        print(f"Access to package '{package_id}' revoked for user '{username}'.")

    @app.cli.group('database')
    def db_cli():
        """Database commands."""
        pass

    @db_cli.command('seed')
    def seed_db():
        """Seeds the database with initial data."""
        # Seed superadmin
        superadmin_username = 'superadmin'
        if not User.query.filter_by(username=superadmin_username).first():
            print(f"Creating superadmin user: {superadmin_username}")
            password = secrets.token_hex(8)
            admin = User(username=superadmin_username, is_admin=True)
            admin.set_password(password)
            admin.generate_access_token()
            db.session.add(admin)
            print(f"Superadmin '{superadmin_username}' created with password: {password}")
            print(f"Access Token: {admin.access_token}")
        else:
            print(f"User '{superadmin_username}' already exists.")

        # Seed default log retention days
        retention_key = 'DEFAULT_LOG_RETENTION_DAYS'
        if not AppSetting.query.filter_by(key=retention_key).first():
            print("Setting default log retention days...")
            # Get default value from app config
            default_days = app.config.get('DEFAULT_LOG_RETENTION_DAYS', 30)
            setting = AppSetting(key=retention_key, value=str(default_days))
            db.session.add(setting)
            print(f"'{retention_key}' set to '{default_days}'.")
        else:
            print(f"'{retention_key}' already set.")
            
        db.session.commit()
        print("Database seeding complete.")
