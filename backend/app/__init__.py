from flask import Flask, jsonify
from app.config import Config
from app.extensions import jwt, swagger
from app.security.exceptions import AppError


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Eklentileri uygulamaya bağla
    jwt.init_app(app)
    swagger.init_app(app)

    # Global özel hata yakalayıcı
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"hata": err.mesaj}), err.durum_kodu

    @jwt.unauthorized_loader
    def unauthorized_callback(reason):
        return jsonify({"hata": "Giriş yapmanız gerekiyor (Token eksik)."}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return jsonify({"hata": "Geçersiz oturum anahtarı (Token)."}), 401

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"hata": "Oturum süreniz doldu, lütfen tekrar giriş yapın."}), 401

    # Mevcut Blueprint'ler
    from app.controllers.oda_tipi_controller import oda_tipi_bp
    from app.controllers.misafir_controller import misafir_bp
    from app.controllers.oda_controller import oda_bp
    from app.controllers.rezervasyon_controller import rezervasyon_bp

    # Yeni Blueprint'ler
    from app.controllers.auth_controller import auth_bp
    from app.controllers.personel_controller import personel_bp
    from app.controllers.konaklama_controller import konaklama_bp
    from app.controllers.ek_hizmet_controller import ek_hizmet_bp
    from app.controllers.sezon_fiyati_controller import sezon_fiyati_bp

    app.register_blueprint(oda_tipi_bp)
    app.register_blueprint(misafir_bp)
    app.register_blueprint(oda_bp)
    app.register_blueprint(rezervasyon_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(personel_bp)
    app.register_blueprint(konaklama_bp)
    app.register_blueprint(ek_hizmet_bp)
    app.register_blueprint(sezon_fiyati_bp)

    @app.route('/')
    def index():
        return jsonify({"mesaj": "Otel Rezervasyon Sistemi API Başarıyla Çalışıyor!"})

    return app