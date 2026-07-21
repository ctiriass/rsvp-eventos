from flask import Flask

from config import validar_configuracao
from routes.admin import admin_bp
from routes.admin_convidados import admin_convidados_bp
from routes.admin_eventos import admin_eventos_bp
from routes.admin_disparador import admin_disparador_bp
from routes.admin_exportacao import admin_exportacao_bp
from routes.admin_importacao import admin_importacao_bp
from routes.publico import publico_bp


def create_app() -> Flask:
    validar_configuracao(
        "ADMIN_SECRET",
        "SUPABASE_URL",
        "SUPABASE_KEY",
    )

    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024

    app.register_blueprint(publico_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(admin_convidados_bp)
    app.register_blueprint(admin_exportacao_bp)
    app.register_blueprint(admin_importacao_bp)
    app.register_blueprint(admin_disparador_bp)
    app.register_blueprint(admin_eventos_bp)

    return app


app = create_app()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=True,
    )