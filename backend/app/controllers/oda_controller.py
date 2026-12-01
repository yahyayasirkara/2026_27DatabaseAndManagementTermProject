from flask import Blueprint, jsonify, request
from app.http_utils import json_al
from app.security.decorators import role_required, PERSONEL_ROLLERI, YONETICI
from app.services.oda_service import OdaService

oda_bp = Blueprint('oda', __name__, url_prefix='/api/odalar')
service = OdaService()


@oda_bp.route('/', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def odalari_getir():
    """Odaları listele (personel)
    ---
    tags: [Odalar]
    security: [{Bearer: []}]
    parameters:
      - {name: durum, in: query, type: string, enum: [boş, dolu, temizlikte, bakımda]}
    responses:
      200: {description: Oda listesi}
    """
    return jsonify(service.listele(request.args.get('durum'))), 200


@oda_bp.route('/<int:oda_id>', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def oda_detay(oda_id):
    """Oda detayı (personel)
    ---
    tags: [Odalar]
    security: [{Bearer: []}]
    parameters:
      - {name: oda_id, in: path, type: integer, required: true}
    responses:
      200: {description: Oda}
      404: {description: Bulunamadı}
    """
    return jsonify(service.getir(oda_id)), 200


@oda_bp.route('/', methods=['POST'])
@role_required(YONETICI)
def oda_ekle():
    """Oda ekle (yönetici)
    ---
    tags: [Odalar]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [oda_numarasi, kat, oda_tipi_id]
          properties:
            oda_numarasi: {type: string, example: "305"}
            kat: {type: integer, example: 3}
            oda_tipi_id: {type: integer, example: 1}
            durum: {type: string, enum: [boş, temizlikte, bakımda]}
    responses:
      201: {description: Eklendi}
      409: {description: Oda numarası zaten var}
    """
    return jsonify(service.ekle(json_al())), 201


@oda_bp.route('/<int:oda_id>', methods=['PUT'])
@role_required(YONETICI)
def oda_guncelle(oda_id):
    """Odayı güncelle (yönetici; gönderilmeyen alanlar korunur)
    ---
    tags: [Odalar]
    security: [{Bearer: []}]
    parameters:
      - {name: oda_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          properties:
            oda_numarasi: {type: string}
            kat: {type: integer}
            oda_tipi_id: {type: integer}
            durum: {type: string}
    responses:
      200: {description: Güncellendi}
      404: {description: Bulunamadı}
    """
    return jsonify(service.guncelle(oda_id, json_al())), 200


@oda_bp.route('/<int:oda_id>/durum', methods=['PATCH'])
@role_required(*PERSONEL_ROLLERI)
def oda_durum_guncelle(oda_id):
    """Oda durumunu değiştir (personel). 'dolu' yalnızca check-in ile olur; dolu oda elle değiştirilemez.
    ---
    tags: [Odalar]
    security: [{Bearer: []}]
    parameters:
      - {name: oda_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [durum]
          properties:
            durum: {type: string, enum: [boş, temizlikte, bakımda]}
    responses:
      200: {description: Güncellendi}
      409: {description: Odada aktif konaklama var}
    """
    return jsonify(service.durum_guncelle(oda_id, json_al(("durum",)))), 200


@oda_bp.route('/<int:oda_id>', methods=['DELETE'])
@role_required(YONETICI)
def oda_sil(oda_id):
    """Odayı sil (yönetici)
    ---
    tags: [Odalar]
    security: [{Bearer: []}]
    parameters:
      - {name: oda_id, in: path, type: integer, required: true}
    responses:
      200: {description: Silindi}
      409: {description: Odaya bağlı rezervasyon var}
    """
    return jsonify(service.sil(oda_id)), 200
