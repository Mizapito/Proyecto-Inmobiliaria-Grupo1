# Objetos compartidos por toda la aplicación.
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt

db = SQLAlchemy()            # COMP-B08 Acceso a datos
login_manager = LoginManager()  # COMP-B09 Seguridad y roles (sesiones)
bcrypt = Bcrypt()            # RNF-02 contraseñas con hash bcrypt
