from flask import Blueprint, jsonify
from app.http_utils import json_al
from app.security.decorators import role_required, mevcut_kullanici
from app.services.auth_service import AuthService

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')
service = AuthService()


@auth_bp.route('/kayit', methods=['POST'])
def kayit():
    """Misafir kaydı (rol her zaman misafir)
    ---
    tags: [Kimlik Doğrulama]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [kullanici_adi, sifre, ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi]
          properties:
            kullanici_adi: {type: string, example: ayse.yilmaz}
            sifre: {type: string, example: Sifre1234}
            ad: {type: string}
            soyad: {type: string}
            tc_pasaport_no: {type: string}
            telefon: {type: string, example: "+90 555 123 45 67"}
            eposta: {type: string}
            dogum_tarihi: {type: string, example: "1995-04-21"}
    responses:
      201: {description: Kayıt oluşturuldu}
      400: {description: Geçersiz veri}
      409: {description: Kullanıcı adı, TC veya e-posta zaten kayıtlı}
    """
    return jsonify(service.kayit(json_al())), 201


@auth_bp.route('/giris', methods=['POST'])
def giris():
    """Giriş yap ve JWT al
    ---
    tags: [Kimlik Doğrulama]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [kullanici_adi, sifre]
          properties:
            kullanici_adi: {type: string, example: admin}
            sifre: {type: string}
    responses:
      200: {description: access_token ve kullanıcı bilgisi}
      401: {description: Kullanıcı adı veya şifre hatalı}
      429: {description: Çok fazla hatalı deneme}
    """
    return jsonify(service.giris(json_al())), 200


@auth_bp.route('/profil', methods=['GET'])
@role_required()
def profil():
    """Giriş yapmış kullanıcının profili
    ---
    tags: [Kimlik Doğrulama]
    security: [{Bearer: []}]
    responses:
      200: {description: Kullanıcı bilgisi}
      401: {description: Giriş gerekli}
    """
    return jsonify(service.profil(mevcut_kullanici())), 200


@auth_bp.route('/sifre', methods=['PUT'])
@role_required()
def sifre_degistir():
    """Kendi şifreni değiştir
    ---
    tags: [Kimlik Doğrulama]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [mevcut_sifre, yeni_sifre]
          properties:
            mevcut_sifre: {type: string}
            yeni_sifre: {type: string}
    responses:
      200: {description: Şifre güncellendi}
      401: {description: Mevcut şifre hatalı}
    """
    return jsonify(service.sifre_degistir(mevcut_kullanici(), json_al())), 200
