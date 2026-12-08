import unittest
from datetime import date
from decimal import Decimal
from tests import _ortam  # noqa: F401
from app.http_utils import tam_sayi, ondalik, tarih, misafir_alanlari, sifre_dogrula, kullanici_adi_dogrula
from app.security.exceptions import AppError
from app.entities.oda import Oda
from app.entities.oda_tipi import OdaTipi
from app.entities.rezervasyon import Rezervasyon


class DogrulamaTestleri(unittest.TestCase):
    def test_tam_sayi(self):
        self.assertEqual(tam_sayi("5", "x"), 5)
        for kotu in (True, "abc", 1.5, None, ""):
            with self.assertRaises(AppError):
                tam_sayi(kotu, "x")
        with self.assertRaises(AppError):
            tam_sayi(0, "x", minimum=1)

    def test_ondalik(self):
        self.assertEqual(ondalik("12.345", "t"), Decimal("12.35"))
        for kotu in ("abc", "NaN", "Infinity", -1):
            with self.assertRaises(AppError):
                ondalik(kotu, "t")
        with self.assertRaises(AppError):
            ondalik(0, "t", kesin_pozitif=True)

    def test_tarih(self):
        self.assertEqual(tarih("2026-12-01", "t"), date(2026, 12, 1))
        for kotu in ("01.12.2026", "2026-13-01", 5, None):
            with self.assertRaises(AppError):
                tarih(kotu, "t")

    def test_sifre_ve_kullanici_adi(self):
        sifre_dogrula("Abcdef12")
        for kotu in ("kisa1", "sadeceharfler", "12345678"):
            with self.assertRaises(AppError):
                sifre_dogrula(kotu)
        kullanici_adi_dogrula("ayse.y-1")
        with self.assertRaises(AppError):
            kullanici_adi_dogrula("a b")

    def test_misafir_alanlari(self):
        veri = dict(ad="Ayşe", soyad="Yılmaz", tc_pasaport_no="12345678901", telefon="+90 555 123 45 67",
                    eposta="a@b.com", dogum_tarihi="1990-05-05")
        temiz = misafir_alanlari(veri)
        self.assertEqual(temiz["dogum_tarihi"], date(1990, 5, 5))
        # kısmi güncelleme: eksik alanlar mevcut kayıttan gelir
        self.assertEqual(misafir_alanlari({"ad": "Zeynep"}, veri)["soyad"], "Yılmaz")
        # eposta/dogum_tarihi artık zorunlu ve doğrulanıyor
        for alan, kotu in (("eposta", "yanlis"), ("telefon", "abc"), ("dogum_tarihi", "2999-01-01")):
            with self.assertRaises(AppError):
                misafir_alanlari({**veri, alan: kotu})
        with self.assertRaises(AppError):
            misafir_alanlari({k: v for k, v in veri.items() if k != "eposta"})


class EntityTestleri(unittest.TestCase):
    def test_oda_kapasite_ile_olusur(self):
        """Eski hata: Oda(**satir) 'kapasite' yüzünden TypeError veriyordu."""
        satir = {"id": 1, "oda_numarasi": "101", "kat": 1, "oda_tipi_id": 1, "durum": "boş",
                 "tip_adi": "standart", "kapasite": 2, "temel_fiyat": Decimal("1500.00")}
        d = Oda(**satir).to_dict()
        self.assertEqual(d["kapasite"], 2)
        self.assertEqual(d["temel_fiyat"], 1500.0)

    def test_oda_tipi_veritabani_sutunlariyla_olusur(self):
        """Eski hata: OdaTipi 'ad'/'taban_fiyat' bekliyordu, tabloda tip_adi/temel_fiyat var."""
        d = OdaTipi(**{"id": 1, "tip_adi": "standart", "kapasite": 2, "aciklama": None,
                       "temel_fiyat": Decimal("1500.00")}).to_dict()
        self.assertEqual(d["tip_adi"], "standart")
        self.assertEqual(d["temel_fiyat"], 1500.0)

    def test_fazla_sutun_cokertmez(self):
        r = Rezervasyon(id=1, misafir_id=1, oda_id=1, giris_tarihi=date(2026, 1, 1), cikis_tarihi=date(2026, 1, 2),
                        kisi_sayisi=1, durum="beklemede", olusturma_tarihi=None, bilinmeyen_sutun=5)
        self.assertEqual(r.to_dict()["giris_tarihi"], "2026-01-01")


if __name__ == "__main__":
    unittest.main()
