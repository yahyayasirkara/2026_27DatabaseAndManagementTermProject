from flask import Blueprint, jsonify, request
from app.http_utils import json_al
from app.security.decorators import role_required, PERSONEL_ROLLERI
from app.services.temizlik_service import TemizlikService

temizlik_bp = Blueprint('temizlik', __name__, url_prefix='/api/temizlik')
service = TemizlikService()


@temizlik_bp.route('/', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def temizlik_kayitlari():
    """Temizlik kayıtlarını listele (personel)
    ---
    tags: [Temizlik]
    security: [{Bearer: []}]
    parameters:
      - {name: oda_id, in: query, type: integer}
      - {name: durum, in: query, type: string, enum: [temizlendi, kontrol_bekliyor, onaylandı]}
      - {name: limit, in: query, type: integer, default: 100}
    responses:
      200: {description: Temizlik kayıtları}
    """
    return jsonify(service.listele(
        request.args.get('oda_id', type=int), request.args.get('durum'),
        request.args.get('limit', default=100, type=int))), 200


@temizlik_bp.route('/', methods=['POST'])
@role_required(*PERSONEL_ROLLERI)
def temizlik_ekle():
    """Temizlik kaydı ekle: 'temizlendi' kaydı 'temizlikte' odayı otomatik 'boş' yapar
    ---
    tags: [Temizlik]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [oda_id, personel_id]
          properties:
            oda_id: {type: integer, example: 10}
            personel_id: {type: integer, description: Kat görevlisi personel ID, example: 4}
            durum: {type: string, enum: [temizlendi, kontrol_bekliyor, onaylandı]}
    responses:
      201: {description: Kayıt eklendi, oda durumu döner}
      400: {description: Personel kat görevlisi değil}
    """
    return jsonify(service.ekle(json_al())), 201


@temizlik_bp.route('/<int:kayit_id>/durum', methods=['PATCH'])
@role_required(*PERSONEL_ROLLERI)
def temizlik_durum(kayit_id):
    """Temizlik kaydının durumunu güncelle (örn. kontrol_bekliyor -> onaylandı)
    ---
    tags: [Temizlik]
    security: [{Bearer: []}]
    parameters:
      - {name: kayit_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [durum]
          properties:
            durum: {type: string, enum: [temizlendi, kontrol_bekliyor, onaylandı]}
    responses:
      200: {description: Güncellendi}
      404: {description: Bulunamadı}
    """
    return jsonify(service.durum_guncelle(kayit_id, json_al(("durum",)))), 200
