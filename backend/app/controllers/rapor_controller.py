from flask import Blueprint, jsonify, request
from app.security.decorators import role_required, YONETICI
from app.services.rapor_service import RaporService

rapor_bp = Blueprint('rapor', __name__, url_prefix='/api')
service = RaporService()


@rapor_bp.route('/raporlar/aylik', methods=['GET'])
@role_required(YONETICI)
def aylik_rapor():
    """Aylık doluluk ve gelir raporu (yönetici, sp_aylik_rapor)
    ---
    tags: [Raporlar]
    security: [{Bearer: []}]
    parameters:
      - {name: yil, in: query, type: integer, required: true, example: 2026}
      - {name: ay, in: query, type: integer, required: true, example: 8}
    responses:
      200: {description: Genel özet ve oda tipine göre doluluk}
      400: {description: Geçersiz yıl veya ay}
    """
    return jsonify(service.aylik(request.args.get('yil'), request.args.get('ay'))), 200


@rapor_bp.route('/loglar', methods=['GET'])
@role_required(YONETICI)
def islem_loglari():
    """İşlem günlüğü (yönetici, IslemLog)
    ---
    tags: [Raporlar]
    security: [{Bearer: []}]
    parameters:
      - {name: tablo, in: query, type: string, enum: [Rezervasyon, Odeme, Konaklama, Oda]}
      - {name: kayit_id, in: query, type: integer}
      - {name: kullanici, in: query, type: string}
      - {name: limit, in: query, type: integer, default: 100}
      - {name: offset, in: query, type: integer, default: 0}
    responses:
      200: {description: Log kayıtları (yeniden eskiye)}
    """
    return jsonify(service.loglar(
        request.args.get('tablo'), request.args.get('kayit_id', type=int),
        request.args.get('kullanici'),
        request.args.get('limit', default=100, type=int),
        request.args.get('offset', default=0, type=int))), 200
