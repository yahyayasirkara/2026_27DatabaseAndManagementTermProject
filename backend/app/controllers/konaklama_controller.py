from flask import Blueprint, jsonify, request
from app.http_utils import json_al, json_opsiyonel
from app.security.decorators import role_required, mevcut_kullanici, PERSONEL_ROLLERI
from app.services.konaklama_service import KonaklamaService
from app.services.odeme_service import OdemeService

konaklama_bp = Blueprint('konaklama', __name__, url_prefix='/api/konaklamalar')
service = KonaklamaService()
odeme_service = OdemeService()


@konaklama_bp.route('/', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def konaklamalari_getir():
    """Konaklamaları listele (personel)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: aktif, in: query, type: string, description: "1 veya true ise yalnızca devam eden konaklamalar"}
    responses:
      200: {description: Konaklama listesi}
    """
    return jsonify(service.listele(request.args.get('aktif') in ('1', 'true'))), 200


@konaklama_bp.route('/bugun', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def bugun_giris_cikis():
    """Bugün giriş ve çıkış yapacak misafirler (personel)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    responses:
      200: {description: Günlük giriş/çıkış listesi}
    """
    return jsonify(service.gunluk_liste()), 200


@konaklama_bp.route('/gecmis', methods=['GET'])
@role_required()
def konaklama_gecmisi():
    """Konaklama geçmişi (misafir kendisininkini; personel misafir_id vererek görür)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: misafir_id, in: query, type: integer, description: Yalnızca personel için zorunlu}
    responses:
      200: {description: Geçmiş konaklamalar}
      403: {description: Başkasının geçmişi}
    """
    return jsonify(service.gecmis(mevcut_kullanici(), request.args.get('misafir_id', type=int))), 200


@konaklama_bp.route('/<int:konaklama_id>', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def konaklama_detay(konaklama_id):
    """Konaklama detayı (personel)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: konaklama_id, in: path, type: integer, required: true}
    responses:
      200: {description: Konaklama}
      404: {description: Bulunamadı}
    """
    return jsonify(service.getir(konaklama_id)), 200


@konaklama_bp.route('/check-in', methods=['POST'])
@role_required(*PERSONEL_ROLLERI)
def check_in():
    """Check-in (onaylı rezervasyon, giriş tarihi gelmiş, oda boş olmalı)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [rezervasyon_id]
          properties:
            rezervasyon_id: {type: integer, example: 198}
            giris_yapan_personel_id: {type: integer, description: Yalnızca yönetici başka personel adına yapabilir}
    responses:
      201: {description: Check-in yapıldı}
      400: {description: Rezervasyon onaylı değil veya tarih uygun değil}
      409: {description: Oda dolu veya zaten check-in yapılmış}
    """
    return jsonify(service.checkin(json_al(), mevcut_kullanici())), 201


@konaklama_bp.route('/<int:konaklama_id>/hizmetler', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def hizmetleri_getir(konaklama_id):
    """Konaklamaya eklenmiş ek hizmetler (personel)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: konaklama_id, in: path, type: integer, required: true}
    responses:
      200: {description: Hizmet kalemleri}
    """
    return jsonify(service.hizmetleri_listele(konaklama_id)), 200


@konaklama_bp.route('/<int:konaklama_id>/hizmetler', methods=['POST'])
@role_required(*PERSONEL_ROLLERI)
def hizmet_ekle(konaklama_id):
    """Konaklamaya ek hizmet ekle (birim fiyat EkHizmet tablosundan alınır, istemciden alınmaz)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: konaklama_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [ek_hizmet_id]
          properties:
            ek_hizmet_id: {type: integer, example: 1}
            adet: {type: integer, example: 2}
    responses:
      201: {description: Eklendi}
      409: {description: Check-out yapılmış konaklama}
    """
    return jsonify(service.hizmet_ekle(konaklama_id, json_al())), 201


@konaklama_bp.route('/<int:konaklama_id>/hizmetler/<int:kalem_id>', methods=['DELETE'])
@role_required(*PERSONEL_ROLLERI)
def hizmet_sil(konaklama_id, kalem_id):
    """Hizmet kalemini sil (yalnızca devam eden konaklamada)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: konaklama_id, in: path, type: integer, required: true}
      - {name: kalem_id, in: path, type: integer, required: true}
    responses:
      200: {description: Silindi}
      409: {description: Check-out yapılmış konaklama}
    """
    return jsonify(service.hizmet_sil(konaklama_id, kalem_id)), 200


@konaklama_bp.route('/<int:konaklama_id>/tutar', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def tutar_hesapla(konaklama_id):
    """Güncel hesap tutarı (sp_tutar_hesapla: oda ücreti + hizmetler)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: konaklama_id, in: path, type: integer, required: true}
    responses:
      200: {description: Oda ücreti, hizmet ücreti, genel toplam}
      404: {description: Bulunamadı}
    """
    return jsonify(service.tutar_hesapla(konaklama_id)), 200


@konaklama_bp.route('/<int:konaklama_id>/check-out', methods=['POST'])
@role_required(*PERSONEL_ROLLERI)
def check_out(konaklama_id):
    """Check-out (sp_checkout: konaklamayı kapatır, kalan tutarı tahsil eder). Erken çıkış/uzatma için önce rezervasyonun cikis_tarihi güncellenir
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: konaklama_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        schema:
          type: object
          properties:
            odeme_turu: {type: string, enum: [nakit, kart], example: kart}
            cikis_yapan_personel_id: {type: integer, description: Yalnızca yönetici başka personel adına yapabilir}
    responses:
      200: {description: Check-out tamamlandı, özet döner}
      409: {description: Konaklama zaten kapatılmış}
    """
    return jsonify(service.checkout(konaklama_id, json_opsiyonel(), mevcut_kullanici())), 200


@konaklama_bp.route('/<int:konaklama_id>/odemeler', methods=['GET'])
@role_required(*PERSONEL_ROLLERI)
def odemeleri_getir(konaklama_id):
    """Konaklamanın ödemeleri (personel)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: konaklama_id, in: path, type: integer, required: true}
    responses:
      200: {description: Ödeme listesi}
    """
    return jsonify(odeme_service.listele(konaklama_id)), 200


@konaklama_bp.route('/<int:konaklama_id>/odemeler', methods=['POST'])
@role_required(*PERSONEL_ROLLERI)
def odeme_ekle(konaklama_id):
    """Ödeme ekle (check-out sonrası kalan borcu aşamaz; açık konaklamada ön ödeme alınabilir)
    ---
    tags: [Konaklama]
    security: [{Bearer: []}]
    parameters:
      - {name: konaklama_id, in: path, type: integer, required: true}
      - in: body
        name: govde
        required: true
        schema:
          type: object
          required: [tutar, odeme_turu]
          properties:
            tutar: {type: number, example: 1500}
            odeme_turu: {type: string, enum: [nakit, kart]}
    responses:
      201: {description: Ödeme kaydedildi}
      409: {description: Ödeme kalan borcu aşıyor}
    """
    return jsonify(odeme_service.ekle(konaklama_id, json_al())), 201
