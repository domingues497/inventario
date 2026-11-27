from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect

db = SQLAlchemy()

migrate = Migrate(
    compare_type=True,
    version_table="alembic_version",
    version_table_schema="inventario",
    include_schemas=True
)

login_manager = LoginManager()
csrf = CSRFProtect()
