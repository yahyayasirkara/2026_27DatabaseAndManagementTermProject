from flask import Blueprint, jsonify
from app.http_utils import json_al
from app.security.decorators import role_required, mevcut_kullanici, PERSONEL_ROLLERI, YONETICI
from app.services.misafir_service import MisafirService

misafir_bp = Blueprint('misafir', __name__, url_prefix='/api/misafirler')
service = MisafirService()


@misafir_bp.route('/', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def misafirleri_getir():
    """Misafirleri listele (personel)
    ---
    tags: [Misafirler]
    security: [{Bearer: []}]
    responses:
      200: {description: Misafir listesi}
    """
    return jsonify(service.listele()), 200


@misafir_bp.route('/<int:misafir_id>', methods=['GET'])
@role_required()
def misafir_detay(misafir_id):
    """Misafir detayı (personel; misafir yalnızca kendi kaydını görür)
    ---
    tags: [Misafirler]
    security: [{Bearer: []}]
    parameters:
      - {name: misafir_id, in: path, type: integer, required: true}
    responses:
      200: {description: Misafir}
      403: {description: Başkasının kaydı}
      404: {description: Bulunamadı}
    """
    return jsonify(service.getir(misafir_id, mevcut_kullanici())), 200


@misafir_bp.route('/', methods=['POST'])
@role_required(*PERSONEL_ROLLERI)
def misafir_ekle():
    """Misafir ekle (personel; hesapsız misafir kaydı)
    ---
    tags: [Misafirler]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [ad, soyad, tc_pasaport_no, telefon, eposta, dogum_tarihi]
          properties:
            ad: {type: string}
            soyad: {type: string}
            tc_pasaport_no: {type: string}
            telefon: {type: string, example: "+90 555 123 45 67"}
            eposta: {type: string}
            dogum_tarihi: {type: string, example: "1990-01-31"}
    responses:
      201: {description: Eklendi}
      409: {description: TC veya e-posta zaten kayıtlı}
    """
    return jsonify(service.ekle(json_al())), 201


@misafir_bp.route('/<int:misafir_id>', methods=['PUT'])
@role_required(*PERSONEL_ROLLERI)
def misafir_guncelle(misafir_id):
    """Misafiri güncelle (personel; gönderilmeyen alanlar korunur)
    ---
    tags: [Misafirler]
    security: [{Bearer: []}]
    parameters:
      - {name: misafir_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          properties:
            ad: {type: string}
            soyad: {type: string}
            tc_pasaport_no: {type: string}
            telefon: {type: string}
            eposta: {type: string}
            dogum_tarihi: {type: string}
    responses:
      200: {description: Güncellendi}
      404: {description: Bulunamadı}
    """
    return jsonify(service.guncelle(misafir_id, json_al())), 200


@misafir_bp.route('/<int:misafir_id>', methods=['DELETE'])
@role_required(YONETICI)
def misafir_sil(misafir_id):
    """Misafiri sil (yönetici)
    ---
    tags: [Misafirler]
    security: [{Bearer: []}]
    parameters:
      - {name: misafir_id, in: path, type: integer, required: true}
    responses:
      200: {description: Silindi}
      409: {description: Misafire bağlı rezervasyon var}
    """
    return jsonify(service.sil(misafir_id)), 200
