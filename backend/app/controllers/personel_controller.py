from flask import Blueprint, jsonify
from app.http_utils import json_al
from app.security.decorators import role_required, mevcut_kullanici, YONETICI
from app.services.personel_service import PersonelService

personel_bp = Blueprint('personel', __name__, url_prefix='/api/personel')
service = PersonelService()


@personel_bp.route('/', methods=['GET'])
@role_required(YONETICI)
def personelleri_getir():
    """Personeli listele (yönetici)
    ---
    tags: [Personel]
    security: [{Bearer: []}]
    responses:
      200: {description: Personel listesi (varsa giriş hesabı bilgisiyle)}
    """
    return jsonify(service.listele()), 200


@personel_bp.route('/<int:personel_id>', methods=['GET'])
@role_required(YONETICI)
def personel_detay(personel_id):
    """Personel detayı (yönetici)
    ---
    tags: [Personel]
    security: [{Bearer: []}]
    parameters:
      - {name: personel_id, in: path, type: integer, required: true}
    responses:
      200: {description: Personel}
      404: {description: Bulunamadı}
    """
    return jsonify(service.getir(personel_id)), 200


@personel_bp.route('/', methods=['POST'])
@role_required(YONETICI)
def personel_ekle():
    """Personel ekle (yönetici). kullanici_adi ve sifre verilirse resepsiyon/yönetici için giriş hesabı da açılır
    ---
    tags: [Personel]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [ad, soyad, gorev, ise_giris_tarihi]
          properties:
            ad: {type: string}
            soyad: {type: string}
            gorev: {type: string, enum: [resepsiyon, kat görevlisi, yönetici]}
            ise_giris_tarihi: {type: string, example: "2025-03-01"}
            kullanici_adi: {type: string}
            sifre: {type: string}
    responses:
      201: {description: Eklendi}
      409: {description: Kullanıcı adı zaten var}
    """
    return jsonify(service.ekle(json_al())), 201


@personel_bp.route('/<int:personel_id>', methods=['PUT'])
@role_required(YONETICI)
def personel_guncelle(personel_id):
    """Personeli güncelle (yönetici). Görev değişirse giriş hesabının rolü de güncellenir
    ---
    tags: [Personel]
    security: [{Bearer: []}]
    parameters:
      - {name: personel_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          properties:
            ad: {type: string}
            soyad: {type: string}
            gorev: {type: string, enum: [resepsiyon, kat görevlisi, yönetici]}
            ise_giris_tarihi: {type: string}
    responses:
      200: {description: Güncellendi}
      404: {description: Bulunamadı}
    """
    return jsonify(service.guncelle(personel_id, json_al(), mevcut_kullanici())), 200


@personel_bp.route('/<int:personel_id>', methods=['DELETE'])
@role_required(YONETICI)
def personel_sil(personel_id):
    """Personeli sil (yönetici; kendinizi silemezsiniz)
    ---
    tags: [Personel]
    security: [{Bearer: []}]
    parameters:
      - {name: personel_id, in: path, type: integer, required: true}
    responses:
      200: {description: Silindi}
      409: {description: Personele bağlı kayıtlar var}
    """
    return jsonify(service.sil(personel_id, mevcut_kullanici())), 200
