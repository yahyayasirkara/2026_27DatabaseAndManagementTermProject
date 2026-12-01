from flask import Blueprint, jsonify, request
from app.http_utils import json_al
from app.security.decorators import role_required, mevcut_kullanici, PERSONEL_ROLLERI, YONETICI
from app.services.rezervasyon_service import RezervasyonService

rezervasyon_bp = Blueprint('rezervasyon', __name__, url_prefix='/api/rezervasyonlar')
service = RezervasyonService()


@rezervasyon_bp.route('/', methods=['GET'])
@role_required()
def rezervasyonlari_getir():
    """Rezervasyonları listele (personel hepsini, misafir yalnızca kendisininkileri görür)
    ---
    tags: [Rezervasyonlar]
    security: [{Bearer: []}]
    parameters:
      - {name: durum, in: query, type: string, enum: [beklemede, onaylı, iptal, tamamlandı]}
      - {name: misafir_id, in: query, type: integer}
      - {name: oda_id, in: query, type: integer}
    responses:
      200: {description: Rezervasyon listesi}
    """
    return jsonify(service.listele(
        mevcut_kullanici(),
        request.args.get('durum'),
        request.args.get('misafir_id', type=int),
        request.args.get('oda_id', type=int))), 200


@rezervasyon_bp.route('/musait-odalar', methods=['GET'])
def musait_odalari_getir():
    """Tarih aralığında müsait odalar (herkese açık, sp_musait_odalar)
    ---
    tags: [Rezervasyonlar]
    parameters:
      - {name: giris, in: query, type: string, required: true, description: YYYY-AA-GG}
      - {name: cikis, in: query, type: string, required: true, description: YYYY-AA-GG}
      - {name: oda_tipi_id, in: query, type: integer}
    responses:
      200: {description: Müsait odalar ve toplam fiyat}
      400: {description: Geçersiz tarih}
    """
    return jsonify(service.musait_odalar(
        request.args.get('giris'), request.args.get('cikis'),
        request.args.get('oda_tipi_id', type=int))), 200


@rezervasyon_bp.route('/<int:rezervasyon_id>', methods=['GET'])
@role_required()
def rezervasyon_detay(rezervasyon_id):
    """Rezervasyon detayı (misafir yalnızca kendisininkini görür)
    ---
    tags: [Rezervasyonlar]
    security: [{Bearer: []}]
    parameters:
      - {name: rezervasyon_id, in: path, type: integer, required: true}
    responses:
      200: {description: Rezervasyon}
      403: {description: Başkasının rezervasyonu}
      404: {description: Bulunamadı}
    """
    return jsonify(service.getir(rezervasyon_id, mevcut_kullanici())), 200


@rezervasyon_bp.route('/', methods=['POST'])
@role_required()
def rezervasyon_ekle():
    """Rezervasyon oluştur. Misafir kendi adına ve 'beklemede'; personel istediği misafir için (beklemede/onaylı) açar
    ---
    tags: [Rezervasyonlar]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [oda_id, giris_tarihi, cikis_tarihi]
          properties:
            misafir_id: {type: integer, description: Yalnızca personel için zorunlu}
            oda_id: {type: integer, example: 3}
            giris_tarihi: {type: string, example: "2026-12-20"}
            cikis_tarihi: {type: string, example: "2026-12-23"}
            kisi_sayisi: {type: integer, example: 2}
            durum: {type: string, enum: [beklemede, onaylı], description: Yalnızca personel}
    responses:
      201: {description: Oluşturuldu}
      400: {description: Geçersiz veri, geçmiş tarih veya kapasite aşımı}
      409: {description: Oda bu tarihlerde dolu}
    """
    return jsonify(service.olustur(json_al(), mevcut_kullanici())), 201


@rezervasyon_bp.route('/<int:rezervasyon_id>', methods=['PUT'])
@role_required(*PERSONEL_ROLLERI)
def rezervasyon_guncelle(rezervasyon_id):
    """Rezervasyonu güncelle (personel; gönderilmeyen alanlar korunur)
    ---
    tags: [Rezervasyonlar]
    security: [{Bearer: []}]
    parameters:
      - {name: rezervasyon_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          properties:
            misafir_id: {type: integer}
            oda_id: {type: integer}
            giris_tarihi: {type: string}
            cikis_tarihi: {type: string}
            kisi_sayisi: {type: integer}
            durum: {type: string}
    responses:
      200: {description: Güncellendi}
      404: {description: Bulunamadı}
      409: {description: Çakışma veya tamamlanmış rezervasyon}
    """
    return jsonify(service.guncelle(rezervasyon_id, json_al())), 200


@rezervasyon_bp.route('/<int:rezervasyon_id>/durum', methods=['PATCH'])
@role_required()
def rezervasyon_durum_guncelle(rezervasyon_id):
    """Rezervasyon durumunu değiştir. 'tamamlandı' yalnızca check-out ile olur; misafir yalnızca kendi rezervasyonunu iptal edebilir
    ---
    tags: [Rezervasyonlar]
    security: [{Bearer: []}]
    parameters:
      - {name: rezervasyon_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [durum]
          properties:
            durum: {type: string, enum: [beklemede, onaylı, iptal]}
    responses:
      200: {description: Güncellendi}
      403: {description: Yetki yok}
      409: {description: Geçersiz durum geçişi}
    """
    return jsonify(service.durum_degistir(rezervasyon_id, json_al(("durum",)), mevcut_kullanici())), 200


@rezervasyon_bp.route('/<int:rezervasyon_id>', methods=['DELETE'])
@role_required(YONETICI)
def rezervasyon_sil(rezervasyon_id):
    """Rezervasyonu sil (yönetici)
    ---
    tags: [Rezervasyonlar]
    security: [{Bearer: []}]
    parameters:
      - {name: rezervasyon_id, in: path, type: integer, required: true}
    responses:
      200: {description: Silindi}
      409: {description: Konaklama kaydı olan rezervasyon silinemez}
    """
    return jsonify(service.sil(rezervasyon_id)), 200
