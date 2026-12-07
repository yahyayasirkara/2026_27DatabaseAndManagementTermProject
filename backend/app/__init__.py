import os
import mysql.connector
from flask import Flask, jsonify, send_from_directory
from werkzeug.exceptions import HTTPException
from app.config import Config
from app.errors import db_hatasini_cevir
from app.extensions import jwt, swagger
from app.security.exceptions import AppError


def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.json.ensure_ascii = False   # Türkçe karakterler \uXXXX olarak değil okunur biçimde döner

    if not app.config.get("JWT_ANAHTAR_TANIMLI", True):
        app.logger.warning(
            "JWT_SECRET_KEY .env içinde tanımlı değil: rastgele geçici anahtar kullanılıyor "
            "(sunucu yeniden başlayınca token'lar geçersiz olur).")

    jwt.init_app(app)
    swagger.init_app(app)

    # ---------- hata yönetimi: tüm hatalar {"hata": "..."} biçiminde JSON döner ----------
    @app.errorhandler(AppError)
    def handle_app_error(err):
        return jsonify({"hata": err.mesaj}), err.durum_kodu

    @app.errorhandler(mysql.connector.Error)
    def handle_db_error(err):
        app_err = db_hatasini_cevir(err)
        return jsonify({"hata": app_err.mesaj}), app_err.durum_kodu

    @app.errorhandler(HTTPException)
    def handle_http_error(err):
        return jsonify({"hata": err.description}), err.code

    @app.errorhandler(Exception)
    def handle_unexpected(err):
        app.logger.exception("Beklenmeyen hata: %s", err)
        return jsonify({"hata": "Beklenmeyen bir sunucu hatası oluştu."}), 500

    @jwt.unauthorized_loader
    def unauthorized_callback(reason):
        return jsonify({"hata": "Giriş yapmanız gerekiyor (Token eksik)."}), 401

    @jwt.invalid_token_loader
    def invalid_token_callback(reason):
        return jsonify({"hata": "Geçersiz oturum anahtarı (Token)."}), 401

    @jwt.expired_token_loader
    def expired_token_callback(jwt_header, jwt_payload):
        return jsonify({"hata": "Oturum süreniz doldu, lütfen tekrar giriş yapın."}), 401

    # ---------- blueprint'ler ----------
    from app.controllers.auth_controller import auth_bp
    from app.controllers.oda_tipi_controller import oda_tipi_bp
    from app.controllers.oda_controller import oda_bp
    from app.controllers.misafir_controller import misafir_bp
    from app.controllers.rezervasyon_controller import rezervasyon_bp
    from app.controllers.konaklama_controller import konaklama_bp
    from app.controllers.ek_hizmet_controller import ek_hizmet_bp
    from app.controllers.sezon_fiyati_controller import sezon_fiyati_bp
    from app.controllers.personel_controller import personel_bp
    from app.controllers.temizlik_controller import temizlik_bp
    from app.controllers.rapor_controller import rapor_bp

    for bp in (auth_bp, oda_tipi_bp, oda_bp, misafir_bp, rezervasyon_bp, konaklama_bp,
               ek_hizmet_bp, sezon_fiyati_bp, personel_bp, temizlik_bp, rapor_bp):
        app.register_blueprint(bp)

    # Frontend (../../frontend) aynı sunucudan sunulur: http://127.0.0.1:5000/arayuz/  (CORS gerekmez)
    frontend_klasoru = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "frontend")

    @app.route('/arayuz/')
    @app.route('/arayuz/<path:dosya>')
    def arayuz(dosya="index.html"):
        return send_from_directory(frontend_klasoru, dosya)

    @app.route('/')
    def index():
        return jsonify({"mesaj": "Otel Rezervasyon Sistemi API Başarıyla Çalışıyor!", "dokumantasyon": "/apidocs/", "arayuz": "/arayuz/"})

    return app
