import unittest
from datetime import date, timedelta
from decimal import Decimal
from unittest import mock
from tests import _ortam
from tests._ortam import uygulama, SahteBaglanti
from app.entities.rezervasyon import Rezervasyon
from app.entities.oda import Oda
from app.security.exceptions import AppError

BUGUN = date.today()
GELECEK = BUGUN + timedelta(days=10)


def rez(durum="onaylı", misafir_id=7, giris=GELECEK, cikis=GELECEK + timedelta(days=3), kisi=2):
    return Rezervasyon(id=5, misafir_id=misafir_id, oda_id=3, giris_tarihi=giris, cikis_tarihi=cikis,
                       kisi_sayisi=kisi, durum=durum, olusturma_tarihi=None)


PERSONEL = {"rol": "resepsiyon", "personel_id": 2, "misafir_id": None}
YONETICI = {"rol": "yönetici", "personel_id": 1, "misafir_id": None}
MISAFIR = {"rol": "misafir", "personel_id": None, "misafir_id": 7}


class RezervasyonKurallari(unittest.TestCase):
    def setUp(self):
        from app.services.rezervasyon_service import RezervasyonService
        self.s = RezervasyonService()
        self.repo = mock.MagicMock()
        self.s.repo = self.repo

    def test_put_gonderilmeyen_alanlari_sifirlamaz(self):
        """Eski hata: PUT'ta durum yoksa 'beklemede', kisi_sayisi yoksa 1 yazılıyordu."""
        self.repo.id_ile_getir.return_value = rez(durum="onaylı", kisi=3)
        self.s.guncelle(5, {"oda_id": 9})
        args = self.repo.guncelle.call_args[0]
        # (id, misafir_id, oda_id, giris, cikis, kisi, durum)
        self.assertEqual(args[2], 9)
        self.assertEqual(args[5], 3)
        self.assertEqual(args[6], "onaylı")

    def test_tamamlanmis_degistirilemez(self):
        self.repo.id_ile_getir.return_value = rez(durum="tamamlandı")
        with self.assertRaises(AppError) as e:
            self.s.guncelle(5, {"kisi_sayisi": 1})
        self.assertEqual(e.exception.durum_kodu, 409)

    def test_bos_put_reddedilir(self):
        self.repo.id_ile_getir.return_value = rez()
        with self.assertRaises(AppError):
            self.s.guncelle(5, {})

    def test_tamamlandi_api_den_atanamaz(self):
        self.repo.id_ile_getir.return_value = rez(durum="onaylı")
        with self.assertRaises(AppError) as e:
            self.s.durum_degistir(5, {"durum": "tamamlandı"}, PERSONEL)
        self.assertEqual(e.exception.durum_kodu, 400)
        with self.assertRaises(AppError):
            self.s.guncelle(5, {"durum": "tamamlandı"})
        with self.assertRaises(AppError):
            self.s.olustur({"oda_id": 1, "misafir_id": 1, "giris_tarihi": str(GELECEK),
                            "cikis_tarihi": str(GELECEK + timedelta(days=1)), "durum": "tamamlandı"}, PERSONEL)

    def test_durum_gecisleri(self):
        self.repo.id_ile_getir.return_value = rez(durum="beklemede")
        self.s.durum_degistir(5, {"durum": "onaylı"}, PERSONEL)
        self.repo.durum_guncelle.assert_called_with(5, "onaylı")
        self.repo.id_ile_getir.return_value = rez(durum="onaylı")
        with self.assertRaises(AppError) as e:   # onaylı -> beklemede yasak
            self.s.durum_degistir(5, {"durum": "beklemede"}, PERSONEL)
        self.assertEqual(e.exception.durum_kodu, 409)
        with self.assertRaises(AppError):        # geçersiz değer artık KeyError/500 değil 400
            self.s.durum_degistir(5, {"durum": "uçtu"}, PERSONEL)

    def test_gecmis_tarih_reddedilir(self):
        with self.assertRaises(AppError) as e:
            self.s.olustur({"oda_id": 1, "misafir_id": 1, "giris_tarihi": str(BUGUN - timedelta(days=1)),
                            "cikis_tarihi": str(BUGUN + timedelta(days=1))}, PERSONEL)
        self.assertIn("Geçmiş", e.exception.mesaj)

    def test_tarih_sirasi_ve_azami_sure(self):
        for giris, cikis in ((GELECEK, GELECEK), (GELECEK, GELECEK - timedelta(days=1)),
                             (GELECEK, GELECEK + timedelta(days=400))):
            with self.assertRaises(AppError):
                self.s.olustur({"oda_id": 1, "misafir_id": 1, "giris_tarihi": str(giris), "cikis_tarihi": str(cikis)}, PERSONEL)

    def test_misafir_kendi_adina_ve_beklemede_olusturur(self):
        self.repo.ekle.return_value = 11
        self.s.olustur({"oda_id": 1, "misafir_id": 999, "durum": "onaylı", "giris_tarihi": str(GELECEK),
                        "cikis_tarihi": str(GELECEK + timedelta(days=2))}, MISAFIR)
        misafir_id, _, _, _, _, durum = self.repo.ekle.call_args[0]
        self.assertEqual((misafir_id, durum), (7, "beklemede"))   # gönderilen 999/onaylı yok sayıldı

    def test_misafir_baskasinin_rezervasyonuna_erisemez(self):
        self.repo.id_ile_getir.return_value = rez(misafir_id=99)
        with self.assertRaises(AppError) as e:
            self.s.getir(5, MISAFIR)
        self.assertEqual(e.exception.durum_kodu, 403)
        with self.assertRaises(AppError):
            self.s.durum_degistir(5, {"durum": "iptal"}, MISAFIR)

    def test_misafir_yalnizca_kendi_rezervasyonunu_iptal_eder(self):
        self.repo.id_ile_getir.return_value = rez(durum="onaylı", misafir_id=7)
        self.s.durum_degistir(5, {"durum": "iptal"}, MISAFIR)
        self.repo.durum_guncelle.assert_called_with(5, "iptal")
        with self.assertRaises(AppError) as e:      # onaylama yetkisi yok
            self.repo.id_ile_getir.return_value = rez(durum="beklemede", misafir_id=7)
            self.s.durum_degistir(5, {"durum": "onaylı"}, MISAFIR)
        self.assertEqual(e.exception.durum_kodu, 403)

    def test_misafir_listesi_kendisine_filtrelenir(self):
        self.repo.tumunu_getir.return_value = []
        self.s.listele(MISAFIR, misafir_id=123)
        self.assertEqual(self.repo.tumunu_getir.call_args[0][0], 7)


class OdaKurallari(unittest.TestCase):
    def setUp(self):
        from app.services.oda_service import OdaService
        self.s = OdaService()
        self.s.repo = mock.MagicMock()

    def oda(self, durum):
        return Oda(id=1, oda_numarasi="101", kat=1, oda_tipi_id=1, durum=durum)

    def test_dolu_oda_elle_degistirilemez_ve_elle_dolu_yapilamaz(self):
        self.s.repo.id_ile_getir.return_value = self.oda("dolu")
        with self.assertRaises(AppError) as e:
            self.s.durum_guncelle(1, {"durum": "boş"})
        self.assertEqual(e.exception.durum_kodu, 409)
        self.s.repo.id_ile_getir.return_value = self.oda("boş")
        with self.assertRaises(AppError):
            self.s.durum_guncelle(1, {"durum": "dolu"})
        self.s.durum_guncelle(1, {"durum": "bakımda"})
        self.s.repo.durum_guncelle.assert_called_with(1, "bakımda")


class KonaklamaKurallari(unittest.TestCase):
    def kur(self, kurallar):
        baglanti = SahteBaglanti(kurallar)
        return baglanti

    def test_hizmet_fiyati_istemciden_alinmaz(self):
        from app.services import konaklama_service as ks
        b = self.kur([("from konaklama", [{"gercek_cikis_zamani": None}]),
                      ("from ekhizmet", [{"birim_fiyat": Decimal("250.00")}])])
        with mock.patch.object(ks, "get_db_connection", return_value=b):
            ks.KonaklamaService().hizmet_ekle(3, {"ek_hizmet_id": 1, "adet": 2, "birim_fiyat": 0.01})
        insert = [p for q, p in b.kayit if q.startswith("insert into konaklamahizmeti")][0]
        self.assertEqual(insert, (3, 1, 2, Decimal("250.00")))
        self.assertEqual(b.commit_sayisi, 1)

    def test_kapanmis_konaklamaya_hizmet_eklenemez_ve_silinemez(self):
        from app.services import konaklama_service as ks
        kapali = [("from konaklama", [{"gercek_cikis_zamani": "2026-01-01"}])]
        for cagri in (lambda s: s.hizmet_ekle(3, {"ek_hizmet_id": 1}), lambda s: s.hizmet_sil(3, 9)):
            with mock.patch.object(ks, "get_db_connection", return_value=self.kur(kapali)):
                with self.assertRaises(AppError) as e:
                    cagri(ks.KonaklamaService())
            self.assertEqual(e.exception.durum_kodu, 409)

    def test_gecersiz_adet(self):
        from app.services.konaklama_service import KonaklamaService
        for adet in (0, -1, "x", 1.5):
            with self.assertRaises(AppError):
                KonaklamaService().hizmet_ekle(3, {"ek_hizmet_id": 1, "adet": adet})

    def test_personel_kimligi(self):
        from app.services.konaklama_service import KonaklamaService
        f = KonaklamaService._personel_id
        self.assertEqual(f({}, PERSONEL, "x"), 2)                              # varsayılan: kendisi
        self.assertEqual(f({"x": 2}, PERSONEL, "x"), 2)
        with self.assertRaises(AppError) as e:                                 # başkası adına yasak
            f({"x": 5}, PERSONEL, "x")
        self.assertEqual(e.exception.durum_kodu, 403)
        self.assertEqual(f({"x": 5}, YONETICI, "x"), 5)                        # yönetici yapabilir

    def test_gecmis_yetkisi(self):
        from app.services.konaklama_service import KonaklamaService
        s = KonaklamaService()
        with self.assertRaises(AppError) as e:
            s.gecmis(MISAFIR, misafir_id=99)
        self.assertEqual(e.exception.durum_kodu, 403)
        with self.assertRaises(AppError) as e:
            s.gecmis(PERSONEL, None)
        self.assertEqual(e.exception.durum_kodu, 400)


class OdemeKurallari(unittest.TestCase):
    def calistir(self, kon, odenen, veri):
        from app.services import odeme_service as os_
        b = SahteBaglanti([("from konaklama", [kon]), ("from odeme", [{"odenen": odenen}])])
        with mock.patch.object(os_, "get_db_connection", return_value=b):
            return os_.OdemeService().ekle(3, veri), b

    def test_kapanmis_konaklamada_borcu_asan_odeme_reddedilir(self):
        kon = {"gercek_cikis_zamani": "2026-01-01", "toplam_tutar": Decimal("1000.00")}
        with self.assertRaises(AppError) as e:
            self.calistir(kon, Decimal("400.00"), {"tutar": 700, "odeme_turu": "kart"})
        self.assertEqual(e.exception.durum_kodu, 409)

    def test_kalan_borc_icinde_odeme_kabul(self):
        kon = {"gercek_cikis_zamani": "2026-01-01", "toplam_tutar": Decimal("1000.00")}
        sonuc, b = self.calistir(kon, Decimal("400.00"), {"tutar": 600, "odeme_turu": "nakit"})
        self.assertEqual(sonuc["kalan_borc"], 0.0)
        self.assertEqual(b.commit_sayisi, 1)

    def test_tamamen_odenmis_konaklama(self):
        kon = {"gercek_cikis_zamani": "2026-01-01", "toplam_tutar": Decimal("1000.00")}
        with self.assertRaises(AppError):
            self.calistir(kon, Decimal("1000.00"), {"tutar": 1, "odeme_turu": "kart"})

    def test_acik_konaklamada_on_odeme_serbest(self):
        kon = {"gercek_cikis_zamani": None, "toplam_tutar": Decimal("0")}
        sonuc, _ = self.calistir(kon, Decimal("0"), {"tutar": 500, "odeme_turu": "kart"})
        self.assertIsNone(sonuc["kalan_borc"])

    def test_gecersiz_girdiler(self):
        from app.services.odeme_service import OdemeService
        for veri in ({}, {"tutar": "abc", "odeme_turu": "kart"}, {"tutar": -5, "odeme_turu": "kart"},
                     {"tutar": 0, "odeme_turu": "kart"}, {"tutar": 5, "odeme_turu": "bitcoin"}, {"tutar": 5}):
            with self.assertRaises(AppError):
                OdemeService().ekle(3, veri)


class PersonelKurallari(unittest.TestCase):
    def test_gorev_degisince_hesap_rolu_guncellenir_veya_kaldirilir(self):
        from app.services import personel_service as ps
        mevcut = {"id": 2, "ad": "A", "soyad": "B", "gorev": "resepsiyon", "ise_giris_tarihi": date(2024, 1, 1)}
        kurallar = [("from personel", [mevcut]), ("from kullanici", [{"id": 40}])]

        b = SahteBaglanti(kurallar)
        with mock.patch.object(ps, "get_db_connection", return_value=b):
            ps.PersonelService().guncelle(2, {"gorev": "yönetici"}, YONETICI)
        self.assertTrue(any(q.startswith("update kullanici set rol") for q in b.sorgular()))

        b = SahteBaglanti(kurallar)
        with mock.patch.object(ps, "get_db_connection", return_value=b):
            ps.PersonelService().guncelle(2, {"gorev": "kat görevlisi"}, YONETICI)
        self.assertTrue(any(q.startswith("delete from kullanici") for q in b.sorgular()))

    def test_yonetici_kendi_yetkisini_dusuremez_ve_kendini_silemez(self):
        from app.services import personel_service as ps
        mevcut = {"id": 1, "ad": "A", "soyad": "B", "gorev": "yönetici", "ise_giris_tarihi": date(2024, 1, 1)}
        with mock.patch.object(ps, "get_db_connection", return_value=SahteBaglanti([("from personel", [mevcut])])):
            with self.assertRaises(AppError):
                ps.PersonelService().guncelle(1, {"gorev": "resepsiyon"}, YONETICI)
        with self.assertRaises(AppError):
            ps.PersonelService().sil(1, YONETICI)

    def test_kat_gorevlisine_hesap_acilamaz(self):
        from app.services.personel_service import PersonelService
        with self.assertRaises(AppError):
            PersonelService().ekle({"ad": "A", "soyad": "B", "gorev": "kat görevlisi",
                                    "ise_giris_tarihi": "2024-01-01", "kullanici_adi": "kat1", "sifre": "Sifre1234"})


class TemizlikKurallari(unittest.TestCase):
    def test_yalnizca_kat_gorevlisi_kayit_yapar(self):
        from app.services import temizlik_service as ts
        b = SahteBaglanti([("from oda", [{"id": 1, "durum": "temizlikte"}]),
                           ("from personel", [{"gorev": "resepsiyon"}])])
        with mock.patch.object(ts, "get_db_connection", return_value=b):
            with self.assertRaises(AppError):
                ts.TemizlikService().ekle({"oda_id": 1, "personel_id": 2})


class GirisKilidi(unittest.TestCase):
    def test_hatali_denemelerden_sonra_429(self):
        from app.services import auth_service as a
        a._BASARISIZ_DENEMELER.clear()
        app = uygulama()
        b = SahteBaglanti([("from kullanici", [])])      # kullanıcı yok
        with app.test_request_context("/", environ_base={"REMOTE_ADDR": "9.9.9.9"}):
            with mock.patch.object(a, "get_db_connection", return_value=b):
                s = a.AuthService()
                for _ in range(3):                         # TestConfig sınırı = 3
                    with self.assertRaises(AppError) as e:
                        s.giris({"kullanici_adi": "x", "sifre": "y"})
                    self.assertEqual(e.exception.durum_kodu, 401)
                with self.assertRaises(AppError) as e:
                    s.giris({"kullanici_adi": "x", "sifre": "y"})
                self.assertEqual(e.exception.durum_kodu, 429)

    def test_seed_sifresi_dogru_calisir(self):
        """Seed'deki tüm demo hesapların hash'i 'Demo2026!' ile doğrulanır."""
        import re
        from werkzeug.security import check_password_hash
        import os
        yol = os.path.join(os.path.dirname(__file__), "..", "..", "database", "seed_data.sql")
        with open(yol, encoding="utf8") as f:
            hashler = re.findall(r"\('[\w.]+', '(pbkdf2:sha256:[^']+)'", f.read())
        self.assertEqual(len(hashler), 13)
        self.assertTrue(all(check_password_hash(h, "Demo2026!") for h in hashler))


if __name__ == "__main__":
    unittest.main()
