from app.database import get_db_connection
from app.entities.base_entity import json_uyumlu
from app.http_utils import tam_sayi, secenek
from app.security.decorators import MISAFIR, YONETICI
from app.security.exceptions import AppError

ODEME_TURLERI = ("nakit", "kart")


def _hazirla(satir):
    return {k: json_uyumlu(v) for k, v in satir.items()}


class KonaklamaService:
    # ---------- yardımcılar ----------
    @staticmethod
    def _personel_id(veri, kullanici, alan):
        """İşlemi yapan personel: varsayılan olarak giriş yapan kullanıcının personel kaydı.
        Başka personel adına işlem yalnızca yönetici yetkisiyle yapılabilir."""
        talep = veri.get(alan)
        kendi = kullanici.get("personel_id")
        if talep is not None:
            talep = tam_sayi(talep, alan, 1)
            if kullanici.get("rol") != YONETICI and talep != kendi:
                raise AppError("Başka bir personel adına işlem yapma yetkiniz yok.", 403)
            return talep
        if kendi is None:
            raise AppError(f"Hesabınıza bağlı personel kaydı yok; '{alan}' alanıyla personel ID belirtin.", 400)
        return kendi

    # ---------- listeleme ----------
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
            cursor.execute(sorgu + " ORDER BY k.id DESC")
            return [_hazirla(s) for s in cursor.fetchall()]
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
            return _hazirla(k)
        finally:
            cursor.close()
            conn.close()

    def gunluk_liste(self):
        """Bugün giriş/çıkış yapacak misafirler (vw_bugun_giris_cikis görünümü)."""
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM vw_bugun_giris_cikis")
            return [_hazirla(s) for s in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    def gecmis(self, kullanici, misafir_id=None):
        """Bir misafirin konaklama geçmişi. Misafir yalnızca kendisini görür; personel misafir_id vermelidir."""
        if kullanici.get("rol") == MISAFIR:
            hedef = kullanici.get("misafir_id")
            if hedef is None or (misafir_id is not None and misafir_id != hedef):
                raise AppError("Yalnızca kendi konaklama geçmişinizi görüntüleyebilirsiniz.", 403)
        else:
            if misafir_id is None:
                raise AppError("'misafir_id' sorgu parametresi zorunludur.", 400)
            hedef = misafir_id

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("""
                SELECT k.id, k.rezervasyon_id, k.gercek_giris_zamani, k.gercek_cikis_zamani, k.toplam_tutar,
                       r.giris_tarihi, r.cikis_tarihi, r.kisi_sayisi, o.oda_numarasi, ot.tip_adi
                FROM Konaklama k
                JOIN Rezervasyon r ON r.id = k.rezervasyon_id
                JOIN Oda o ON o.id = r.oda_id
                JOIN OdaTipi ot ON ot.id = o.oda_tipi_id
                WHERE r.misafir_id = %s
                ORDER BY k.id DESC
            """, (hedef,))
            return [_hazirla(s) for s in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    # ---------- check-in / check-out ----------
    def checkin(self, veri, kullanici):
        rezervasyon_id = tam_sayi(veri.get("rezervasyon_id"), "rezervasyon_id", 1)
        personel_id = self._personel_id(veri, kullanici, "giris_yapan_personel_id")

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Konaklama (rezervasyon_id, giris_yapan_personel_id) VALUES (%s, %s)",
                (rezervasyon_id, personel_id))
            konaklama_id = cursor.lastrowid
            conn.commit()
            return {"mesaj": "Check-in işlemi başarıyla tamamlandı", "konaklama_id": konaklama_id}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def tutar_hesapla(self, konaklama_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            sonuc = cursor.callproc("sp_tutar_hesapla", [konaklama_id, 0, 0, 0])
            return {
                "konaklama_id": konaklama_id,
                "oda_ucreti": float(sonuc[1]),
                "hizmet_ucreti": float(sonuc[2]),
                "genel_toplam": float(sonuc[3]),
            }
        finally:
            cursor.close()
            conn.close()

    def checkout(self, konaklama_id, veri, kullanici):
        personel_id = self._personel_id(veri, kullanici, "cikis_yapan_personel_id")
        odeme_turu = secenek(veri.get("odeme_turu", "kart"), "odeme_turu", ODEME_TURLERI)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.callproc("sp_checkout", [konaklama_id, personel_id, odeme_turu])
            ozet = {}
            for res in cursor.stored_results():
                satir = res.fetchone()
                if satir:
                    ozet = _hazirla(satir)
            return {"mesaj": "Check-out işlemi tamamlandı", "ozet": ozet}
        finally:
            cursor.close()
            conn.close()

    # ---------- ek hizmetler ----------
    def hizmetleri_listele(self, konaklama_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT id FROM Konaklama WHERE id = %s", (konaklama_id,))
            if not cursor.fetchone():
                raise AppError("Konaklama kaydı bulunamadı.", 404)
            cursor.execute("""
                SELECT kh.*, eh.hizmet_adi
                FROM KonaklamaHizmeti kh
                JOIN EkHizmet eh ON eh.id = kh.ek_hizmet_id
                WHERE kh.konaklama_id = %s
                ORDER BY kh.id DESC
            """, (konaklama_id,))
            return [_hazirla(s) for s in cursor.fetchall()]
        finally:
            cursor.close()
            conn.close()

    def hizmet_ekle(self, konaklama_id, veri):
        """Birim fiyat HER ZAMAN EkHizmet tablosundan alınır; istemciden gelen 'birim_fiyat' yok sayılır."""
        if veri.get("ek_hizmet_id") is None:
            raise AppError("'ek_hizmet_id' alanı zorunludur.", 400)
        ek_hizmet_id = tam_sayi(veri["ek_hizmet_id"], "ek_hizmet_id", 1)
        adet = tam_sayi(veri.get("adet", 1), "adet", 1, 1000)

        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            # Satırı kilitle: eşzamanlı check-out ile yarışmayı önler (sp_checkout da aynı satırı kilitler)
            cursor.execute("SELECT gercek_cikis_zamani FROM Konaklama WHERE id = %s FOR UPDATE", (konaklama_id,))
            kon = cursor.fetchone()
            if not kon:
                raise AppError("Konaklama kaydı bulunamadı.", 404)
            if kon["gercek_cikis_zamani"] is not None:
                raise AppError("Check-out yapılmış konaklamaya ek hizmet eklenemez.", 409)

            cursor.execute("SELECT birim_fiyat FROM EkHizmet WHERE id = %s", (ek_hizmet_id,))
            hizmet = cursor.fetchone()
            if not hizmet:
                raise AppError("Ek hizmet bulunamadı.", 404)

            cursor.execute(
                "INSERT INTO KonaklamaHizmeti (konaklama_id, ek_hizmet_id, adet, birim_fiyat) VALUES (%s, %s, %s, %s)",
                (konaklama_id, ek_hizmet_id, adet, hizmet["birim_fiyat"]))
            kalem_id = cursor.lastrowid
            conn.commit()
            return {"mesaj": "Ek hizmet konaklamaya eklendi", "id": kalem_id}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()

    def hizmet_sil(self, konaklama_id, kalem_id):
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute("SELECT gercek_cikis_zamani FROM Konaklama WHERE id = %s FOR UPDATE", (konaklama_id,))
            kon = cursor.fetchone()
            if not kon:
                raise AppError("Konaklama kaydı bulunamadı.", 404)
            if kon["gercek_cikis_zamani"] is not None:
                # Kapanmış konaklamada kalem silinirse toplam_tutar ile ödemeler tutarsızlaşır
                raise AppError("Check-out yapılmış konaklamadan hizmet kalemi silinemez.", 409)
            cursor.execute("DELETE FROM KonaklamaHizmeti WHERE id = %s AND konaklama_id = %s", (kalem_id, konaklama_id))
            silinen = cursor.rowcount
            conn.commit()
            if silinen == 0:
                raise AppError("Konaklama hizmet kalemi bulunamadı.", 404)
            return {"mesaj": "Hizmet kalemi silindi"}
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()
            conn.close()
