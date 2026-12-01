from flask import Blueprint, jsonify
from app.http_utils import json_al
from app.security.decorators import role_required, YONETICI
from app.services.oda_tipi_service import OdaTipiService

oda_tipi_bp = Blueprint('oda_tipi', __name__, url_prefix='/api/oda-tipleri')
service = OdaTipiService()

@oda_tipi_bp.route('/', methods=['GET'])
def oda_tiplerini_getir():
    """Oda tiplerini listele (herkese açık)
    ---
    tags: [Oda Tipleri]
    responses:
      200: {description: Oda tipi listesi}
    """
    return jsonify(service.listele()), 200


@oda_tipi_bp.route('/<int:oda_tipi_id>', methods=['GET'])
def oda_tipi_detay(oda_tipi_id):
    """Oda tipi detayı (herkese açık)
    ---
    tags: [Oda Tipleri]
    parameters:
      - {name: oda_tipi_id, in: path, type: integer, required: true}
    responses:
      200: {description: Oda tipi}
      404: {description: Bulunamadı}
    """
    return jsonify(service.getir(oda_tipi_id)), 200


@oda_tipi_bp.route('/', methods=['POST'])
@role_required(YONETICI)
def oda_tipi_ekle():
    """Oda tipi ekle (yönetici)
    ---
    tags: [Oda Tipleri]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [tip_adi, kapasite, temel_fiyat]
          properties:
            tip_adi: {type: string, example: deluxe}
            kapasite: {type: integer, example: 3}
            aciklama: {type: string}
            temel_fiyat: {type: number, example: 2500}
    responses:
      201: {description: Eklendi}
      409: {description: Aynı isimde tip var}
    """
    return jsonify(service.ekle(json_al())), 201


@oda_tipi_bp.route('/<int:oda_tipi_id>', methods=['PUT'])
@role_required(YONETICI)
def oda_tipi_guncelle(oda_tipi_id):
    """Oda tipini güncelle (yönetici; gönderilmeyen alanlar korunur)
    ---
    tags: [Oda Tipleri]
    security: [{Bearer: []}]
    parameters:
      - {name: oda_tipi_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          properties:
            tip_adi: {type: string}
            kapasite: {type: integer}
            aciklama: {type: string}
            temel_fiyat: {type: number}
    responses:
      200: {description: Güncellendi}
      404: {description: Bulunamadı}
    """
    return jsonify(service.guncelle(oda_tipi_id, json_al())), 200


@oda_tipi_bp.route('/<int:oda_tipi_id>', methods=['DELETE'])
@role_required(YONETICI)
def oda_tipi_sil(oda_tipi_id):
    """Oda tipini sil (yönetici)
    ---
    tags: [Oda Tipleri]
    security: [{Bearer: []}]
    parameters:
      - {name: oda_tipi_id, in: path, type: integer, required: true}
    responses:
      200: {description: Silindi}
      409: {description: Bu tipe bağlı odalar var}
    """
    return jsonify(service.sil(oda_tipi_id)), 200
