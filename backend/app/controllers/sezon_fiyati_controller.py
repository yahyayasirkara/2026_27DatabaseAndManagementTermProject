from flask import Blueprint, jsonify, request
from app.http_utils import json_al
from app.security.decorators import role_required, YONETICI
from app.services.sezon_fiyati_service import SezonFiyatiService

sezon_fiyati_bp = Blueprint('sezon_fiyati', __name__, url_prefix='/api/sezon-fiyatlari')
service = SezonFiyatiService()


@sezon_fiyati_bp.route('/', methods=['GET'])
@role_required()
def sezon_fiyatlarini_getir():
    """Sezon fiyatlarını listele (giriş yapmış herkes)
    ---
    tags: [Sezon Fiyatları]
    security: [{Bearer: []}]
    parameters:
      - {name: oda_tipi_id, in: query, type: integer}
    responses:
      200: {description: Sezon fiyatları}
    """
    return jsonify(service.listele(request.args.get('oda_tipi_id', type=int))), 200


@sezon_fiyati_bp.route('/<int:sezon_id>', methods=['GET'])
@role_required()
def sezon_fiyati_detay(sezon_id):
    """Sezon fiyatı detayı
    ---
    tags: [Sezon Fiyatları]
    security: [{Bearer: []}]
    parameters:
      - {name: sezon_id, in: path, type: integer, required: true}
    responses:
      200: {description: Sezon fiyatı}
      404: {description: Bulunamadı}
    """
    return jsonify(service.getir(sezon_id)), 200


@sezon_fiyati_bp.route('/', methods=['POST'])
@role_required(YONETICI)
def sezon_fiyati_ekle():
    """Sezon fiyatı ekle (yönetici; aynı oda tipinde tarih aralıkları çakışamaz)
    ---
    tags: [Sezon Fiyatları]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [oda_tipi_id, baslangic_tarihi, bitis_tarihi, gecelik_fiyat]
          properties:
            oda_tipi_id: {type: integer}
            baslangic_tarihi: {type: string, example: "2027-06-01"}
            bitis_tarihi: {type: string, example: "2027-08-31"}
            gecelik_fiyat: {type: number, example: 2200}
    responses:
      201: {description: Eklendi}
      409: {description: Tarih aralığı çakışıyor}
    """
    return jsonify(service.ekle(json_al())), 201


@sezon_fiyati_bp.route('/<int:sezon_id>', methods=['PUT'])
@role_required(YONETICI)
def sezon_fiyati_guncelle(sezon_id):
    """Sezon fiyatını güncelle (yönetici)
    ---
    tags: [Sezon Fiyatları]
    security: [{Bearer: []}]
    parameters:
      - {name: sezon_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          properties:
            oda_tipi_id: {type: integer}
            baslangic_tarihi: {type: string}
            bitis_tarihi: {type: string}
            gecelik_fiyat: {type: number}
    responses:
      200: {description: Güncellendi}
      409: {description: Tarih aralığı çakışıyor}
    """
    return jsonify(service.guncelle(sezon_id, json_al())), 200


@sezon_fiyati_bp.route('/<int:sezon_id>', methods=['DELETE'])
@role_required(YONETICI)
def sezon_fiyati_sil(sezon_id):
    """Sezon fiyatını sil (yönetici)
    ---
    tags: [Sezon Fiyatları]
    security: [{Bearer: []}]
    parameters:
      - {name: sezon_id, in: path, type: integer, required: true}
    responses:
      200: {description: Silindi}
      404: {description: Bulunamadı}
    """
    return jsonify(service.sil(sezon_id)), 200
