import mysql.connector
from app.database import get_db_connection
from app.security.exceptions import AppError


class KonaklamaService:
    def _set_app_user(self, cursor, kullanici):
        if kullanici and kullanici.get('kullanici_adi'):
            cursor.execute("SET @app_user = %s", (kullanici['kullanici_adi'],))

    def listele(self, sadece_aktif=False):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            sorgu = """
                SELECT k.*, r.misafir_id, r.oda_id, r.giris_tarihi, r.cikis_tarihi, o.oda_numarasi,
                       CONCAT(m.ad, ' ', m.soyad) AS misafir_ad_soyad
                FROM Konaklama k
                JOIN Rezervasyon r ON r.id = k.rezervasyon_id
                JOIN Oda o ON o.id = r.oda_id
                JOIN Misafir m ON m.id = r.misafir_id
            """
            if sadece_aktif:
                sorgu += " WHERE k.gercek_cikis_zamani IS NULL"
            sorgu += " ORDER BY k.id DESC"
            cursor.execute(sorgu)
            satirlar = cursor.fetchall()
            for s in satirlar:
                for alan in ['gercek_giris_zamani', 'gercek_cikis_zamani', 'giris_tarihi', 'cikis_tarihi']:
                    if s.get(alan):
                        s[alan] = str(s[alan])
                if s.get('toplam_tutar') is not None:
                    s['toplam_tutar'] = float(s['toplam_tutar'])
            return satirlar
        finally:
            cursor.close()
            conn.close()

    def getir(self, konaklama_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM Konaklama WHERE id = %s", (konaklama_id,))
            k = cursor.fetchone()
            if not k:
                raise AppError("Konaklama kaydı bulunamadı.", 404)
            for alan in ['gercek_giris_zamani', 'gercek_cikis_zamani']:
                if k.get(alan):
                    k[alan] = str(k[alan])
            if k.get('toplam_tutar') is not None:
                k['toplam_tutar'] = float(k['toplam_tutar'])
            return k
        finally:
            cursor.close()
            conn.close()

    def checkin(self, veri, kullanici):
        if not veri or not veri.get('rezervasyon_id'):
            raise AppError("'rezervasyon_id' zorunludur.", 400)
        personel_id = veri.get('giris_yapan_personel_id') or kullanici.get('personel_id')
        if not personel_id:
            raise AppError("Check-in yapan personel ID bulunamadı.", 400)

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            self._set_app_user(cursor, kullanici)
            cursor.execute(
                "INSERT INTO Konaklama (rezervasyon_id, giris_yapan_personel_id) VALUES (%s, %s)",
                (veri['rezervasyon_id'], personel_id)
            )
            konaklama_id = cursor.lastrowid
            conn.commit()
            return {"mesaj": "Check-in işlemi başarıyla tamamlandı", "konaklama_id": konaklama_id}
        except mysql.connector.Error as err:
            conn.rollback()
            if err.errno == 45001:
                raise AppError(err.msg, 409)
            if err.errno == 45002:
                raise AppError(err.msg, 400)
            if err.errno == 1062:
                raise AppError("Bu rezervasyon için zaten check-in yapılmış.", 409)
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def tutar_hesapla(self, konaklama_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            sonuc = cursor.callproc('sp_tutar_hesapla', [konaklama_id, 0, 0, 0])
            return {
                "konaklama_id": konaklama_id,
                "oda_ucreti": float(sonuc[1]),
                "hizmet_ucreti": float(sonuc[2]),
                "genel_toplam": float(sonuc[3]),
            }
        except mysql.connector.Error as err:
            if err.errno == 45002:
                raise AppError(err.msg, 404)
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def checkout(self, konaklama_id, veri, kullanici):
        veri = veri or {}
        personel_id = veri.get('cikis_yapan_personel_id') or kullanici.get('personel_id')
        odeme_turu = veri.get('odeme_turu', 'kart')
        if not personel_id:
            raise AppError("Check-out yapan personel ID bulunamadı.", 400)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            self._set_app_user(cursor, kullanici)
            cursor.callproc('sp_checkout', [konaklama_id, personel_id, odeme_turu])
            ozet = {}
            for res in cursor.stored_results():
                satir = res.fetchone()
                if satir:
                    ozet = {k: float(v) if hasattr(v, '__float__') and not isinstance(v, int) else v for k, v in satir.items()}
            return {"mesaj": "Check-out işlemi tamamlandı", "ozet": ozet}
        except mysql.connector.Error as err:
            if err.errno == 45001:
                raise AppError(err.msg, 409)
            if err.errno == 45002:
                raise AppError(err.msg, 400)
            raise AppError(err.msg, 400)
        finally:
            cursor.close()
            conn.close()

    def hizmetleri_listele(self, konaklama_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT kh.*, eh.hizmet_adi
                FROM KonaklamaHizmeti kh
                JOIN EkHizmet eh ON eh.id = kh.ek_hizmet_id
                WHERE kh.konaklama_id = %s
                ORDER BY kh.id DESC
            """, (konaklama_id,))
            satirlar = cursor.fetchall()
            for s in satirlar:
                s['birim_fiyat'] = float(s['birim_fiyat'])
                s['tarih'] = str(s['tarih'])
            return satirlar
        finally:
            cursor.close()
            conn.close()

    def hizmet_ekle(self, konaklama_id, veri):
        if not veri or not veri.get('ek_hizmet_id'):
            raise AppError("'ek_hizmet_id' zorunludur.", 400)
        adet = int(veri.get('adet', 1))
        if adet < 1:
            raise AppError("Adet en az 1 olmalıdır.", 400)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT gercek_cikis_zamani FROM Konaklama WHERE id = %s", (konaklama_id,))
            kon = cursor.fetchone()
            if not kon:
                raise AppError("Konaklama kaydı bulunamadı.", 404)
            if kon['gercek_cikis_zamani'] is not None:
                raise AppError("Check-out yapılmış konaklamaya ek hizmet eklenemez.", 409)

            cursor.execute("SELECT birim_fiyat FROM EkHizmet WHERE id = %s", (veri['ek_hizmet_id'],))
            hizmet = cursor.fetchone()
            if not hizmet:
                raise AppError("Ek hizmet bulunamadı.", 404)

            birim_fiyat = veri.get('birim_fiyat', hizmet['birim_fiyat'])
            cursor.execute(
                "INSERT INTO KonaklamaHizmeti (konaklama_id, ek_hizmet_id, adet, birim_fiyat) VALUES (%s, %s, %s, %s)",
                (konaklama_id, veri['ek_hizmet_id'], adet, birim_fiyat)
            )
            conn.commit()
            return {"mesaj": "Ek hizmet konaklamaya eklendi", "id": cursor.lastrowid}
        finally:
            cursor.close()
            conn.close()

    def hizmet_sil(self, konaklama_id, kalem_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM KonaklamaHizmeti WHERE id = %s AND konaklama_id = %s", (kalem_id, konaklama_id))
            conn.commit()
            if cursor.rowcount == 0:
                raise AppError("Konaklama hizmet kalemi bulunamadı.", 404)
            return {"mesaj": "Hizmet kalemi silindi"}
        finally:
            cursor.close()
            conn.close()