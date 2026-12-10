import json
from app.database import get_db_connection
from app.entities.base_entity import json_uyumlu
from app.http_utils import tam_sayi, secenek
from app.security.exceptions import AppError

LOG_TABLOLARI = ("Rezervasyon", "Odeme", "Konaklama", "Oda")


def _hazirla(satir):
    return {k: json_uyumlu(v) for k, v in satir.items()}


class RaporService:
    def aylik(self, yil, ay):
        """sp_aylik_rapor: genel özet + oda tipine göre doluluk."""
        yil = tam_sayi(yil, "yil", 2000, 2100)
        ay = tam_sayi(ay, "ay", 1, 12)
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.callproc("sp_aylik_rapor", [yil, ay])
            sonuclar = [[_hazirla(s) for s in r.fetchall()] for r in cursor.stored_results()]
            if len(sonuclar) < 2:
                raise AppError("Rapor üretilemedi.", 500)
            return {"ozet": sonuclar[0][0] if sonuclar[0] else {}, "oda_tipine_gore": sonuclar[1]}
        finally:
            cursor.close()
            conn.close()

    def loglar(self, tablo=None, kayit_id=None, kullanici=None, limit=100, offset=0):
        kosullar, params = [], []
        if tablo:
            kosullar.append("tablo_adi = %s")
            params.append(secenek(tablo, "tablo", LOG_TABLOLARI))
        if kayit_id is not None:
            kosullar.append("kayit_id = %s")
            params.append(kayit_id)
        if kullanici:
            kosullar.append("kullanici = %s")
            params.append(kullanici)
        limit = max(1, min(int(limit), 500))
        offset = max(0, int(offset))
        sorgu = "SELECT * FROM IslemLog"
        if kosullar:
            sorgu += " WHERE " + " AND ".join(kosullar)
        sorgu += " ORDER BY id DESC LIMIT %s OFFSET %s"
        params += [limit, offset]

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sorgu, tuple(params))
            satirlar = cursor.fetchall()
        finally:
            cursor.close()
            conn.close()

        sonuc = []
        for s in satirlar:
            for alan in ("eski_deger", "yeni_deger"):
                if isinstance(s.get(alan), (str, bytes, bytearray)):
                    try:
                        s[alan] = json.loads(s[alan])
                    except ValueError:
                        pass
            sonuc.append(_hazirla(s))
        return sonuc
