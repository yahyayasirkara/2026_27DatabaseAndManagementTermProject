from flask import Blueprint, jsonify
from app.http_utils import json_al
from app.security.decorators import role_required, PERSONEL_ROLLERI, YONETICI
from app.services.ek_hizmet_service import EkHizmetService

ek_hizmet_bp = Blueprint('ek_hizmet', __name__, url_prefix='/api/ek-hizmetler')
service = EkHizmetService()


@ek_hizmet_bp.route('/', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def ek_hizmetleri_getir():
    """Ek hizmetleri listele (personel)
    ---
    tags: [Ek Hizmetler]
    security: [{Bearer: []}]
    responses:
      200: {description: Ek hizmet listesi}
    """
    return jsonify(service.listele()), 200


@ek_hizmet_bp.route('/<int:hizmet_id>', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def ek_hizmet_detay(hizmet_id):
    """Ek hizmet detayı (personel)
    ---
    tags: [Ek Hizmetler]
    security: [{Bearer: []}]
    parameters:
      - {name: hizmet_id, in: path, type: integer, required: true}
    responses:
      200: {description: Ek hizmet}
      404: {description: Bulunamadı}
    """
    return jsonify(service.getir(hizmet_id)), 200


@ek_hizmet_bp.route('/', methods=['POST'])
@role_required(YONETICI)
def ek_hizmet_ekle():
    """Ek hizmet ekle (yönetici)
    ---
    tags: [Ek Hizmetler]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [hizmet_adi, birim_fiyat]
          properties:
            hizmet_adi: {type: string, example: Kahvaltı}
            birim_fiyat: {type: number, example: 250}
    responses:
      201: {description: Eklendi}
      409: {description: Aynı isimde hizmet var}
    """
    return jsonify(service.ekle(json_al())), 201


@ek_hizmet_bp.route('/<int:hizmet_id>', methods=['PUT'])
@role_required(YONETICI)
def ek_hizmet_guncelle(hizmet_id):
    """Ek hizmeti güncelle (yönetici)
    ---
    tags: [Ek Hizmetler]
    security: [{Bearer: []}]
    parameters:
      - {name: hizmet_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          properties:
            hizmet_adi: {type: string}
            birim_fiyat: {type: number}
    responses:
      200: {description: Güncellendi}
      404: {description: Bulunamadı}
    """
    return jsonify(service.guncelle(hizmet_id, json_al())), 200


@ek_hizmet_bp.route('/<int:hizmet_id>', methods=['DELETE'])
@role_required(YONETICI)
def ek_hizmet_sil(hizmet_id):
    """Ek hizmeti sil (yönetici)
    ---
    tags: [Ek Hizmetler]
    security: [{Bearer: []}]
    parameters:
      - {name: hizmet_id, in: path, type: integer, required: true}
    responses:
      200: {description: Silindi}
      409: {description: Hizmet konaklamalarda kullanılıyor}
    """
    return jsonify(service.sil(hizmet_id)), 200
