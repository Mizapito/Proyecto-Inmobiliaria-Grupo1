"""Sistema Web de Gestión Inmobiliaria · Grupo 1 · Backend Flask (Incremento 1).

Corre dentro de Apache + mod_wsgi (COMP-B00). Carpetas, igual que en DCOMP-01 / DD-01:
  modulos/    módulos de negocio, un Blueprint por módulo
  servicios/  servicios transversales (acceso a datos, seguridad, bitácora, archivos)

Crea la aplicación, conecta la base de datos y registra los módulos:
  - acceso     (API-01: login, logout, usuario actual)
  - usuarios   (API-01: cuentas y asignación de propietarios al contador)
  - inmuebles  (API-02: portafolio, modalidad, historial, copropietarios)
  - externos   (API-03: inquilinos y administradores externos)        [I1 parte 2]
  - contratos  (API-04: contratos tradicionales y temporales con PDF) [I1 parte 2]
  - inventario (API-05: bienes, historial y valor total)              [I1 parte 2]
  - ingresos_egresos (API-06: cobros (ingresos) y egresos)                             [I1 parte 2]
"""
import os

from flask import Flask, jsonify

from .servicios.extensiones import db, login_manager, bcrypt


def crear_app(config_extra=None):
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "solo-para-desarrollo-cambiar")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
        "DATABASE_URL", "postgresql://inmobiliaria:inmobiliaria@db:5432/inmobiliaria"
    )
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["CARPETA_DOCUMENTOS"] = os.environ.get("CARPETA_DOCUMENTOS", "/data/documentos")
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024   # 10 MB por archivo (igual que Nginx)
    if config_extra:
        app.config.update(config_extra)
    # Se usa el controlador psycopg2 (DADS COMP-B08)
    uri = app.config["SQLALCHEMY_DATABASE_URI"]
    if uri.startswith("postgresql://"):
        app.config["SQLALCHEMY_DATABASE_URI"] = uri.replace("postgresql://", "postgresql+psycopg2://", 1)

    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)

    # Si no hay sesión, la API responde 401 en JSON (no redirige).
    @login_manager.unauthorized_handler
    def sin_sesion():
        return jsonify(error="Debe iniciar sesión"), 401

    from .servicios.usuario import cargar_usuario  # noqa: F401  (registra el user_loader)
    from .modulos.acceso import bp as bp_acceso
    from .modulos.usuarios import bp as bp_usuarios
    from .modulos.inmuebles import bp as bp_inmuebles
    from .modulos.externos import bp as bp_externos
    from .modulos.contratos import bp as bp_contratos
    from .modulos.inventario import bp as bp_inventario
    from .modulos.ingresos_egresos import bp as bp_ingresos_egresos

    app.register_blueprint(bp_acceso, url_prefix="/api/v1/auth")
    app.register_blueprint(bp_usuarios, url_prefix="/api/v1")
    app.register_blueprint(bp_inmuebles, url_prefix="/api/v1")
    app.register_blueprint(bp_externos, url_prefix="/api/v1")
    app.register_blueprint(bp_contratos, url_prefix="/api/v1")
    app.register_blueprint(bp_inventario, url_prefix="/api/v1")
    app.register_blueprint(bp_ingresos_egresos, url_prefix="/api/v1")

    @app.get("/api/v1/salud")
    def salud():
        return jsonify(estado="ok")

    @app.errorhandler(403)
    def prohibido(_e):
        return jsonify(error="Su usuario no tiene permiso para hacer esto. "
                             "Si lo necesita, pídalo al administrador del sistema"), 403

    @app.errorhandler(404)
    def no_encontrado(_e):
        return jsonify(error="No encontramos lo que busca. Puede que ya no exista"), 404

    @app.errorhandler(400)
    def mala_solicitud(e):
        cuerpo = {"error": getattr(e, "description", "Revise los datos: hay algo mal escrito")}
        if getattr(e, "campo", None):     # la pantalla pone el aviso arriba de ese campo
            cuerpo["campo"] = e.campo
        return jsonify(cuerpo), 400

    @app.errorhandler(409)
    def conflicto(e):
        return jsonify(error=getattr(e, "description", "El registro ya existe")), 409

    @app.errorhandler(413)
    def muy_grande(_e):
        return jsonify(error="El archivo pesa demasiado. El máximo es 10 MB"), 413

    @app.errorhandler(500)
    def error_interno(_e):
        return jsonify(error="Algo falló en el sistema y no se guardó nada. Intente otra vez "
                             "en un momento; si sigue igual, avise al administrador"), 500

    from .semilla import registrar_comandos
    registrar_comandos(app)

    return app
