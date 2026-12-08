import ast
import os
import unittest
from unittest import mock
from tests import _ortam
from tests._ortam import uygulama, token_al, baslik
import mysql.connector


class YetkiTestleri(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = uygulama()
        cls.c = cls.app.test_client()
        cls.misafir = baslik(token_al(cls.app, "misafir", misafir_id=7))
        cls.resepsiyon = baslik(token_al(cls.app, "resepsiyon", personel_id=2))
        cls.yonetici = baslik(token_al(cls.app, "yönetici", personel_id=1))

    def kod(self, yontem, url, **kw):
        return getattr(self.c, yontem)(url, **kw).status_code

    def test_tokensiz_korumali_uclar_401(self):
        for yontem, url in [("get", "/api/misafirler/"), ("post", "/api/misafirler/"), ("get", "/api/odalar/"),
                            ("delete", "/api/rezervasyonlar/1"), ("put", "/api/rezervasyonlar/1"),
                            ("patch", "/api/odalar/1/durum"), ("post", "/api/oda-tipleri/"),
                            ("post", "/api/konaklamalar/check-in"), ("get", "/api/temizlik/"),
                            ("get", "/api/loglar"), ("get", "/api/raporlar/aylik"), ("get", "/api/auth/profil")]:
            self.assertEqual(self.kod(yontem, url), 401, f"{yontem} {url}")

    def test_misafir_personel_uclarinda_403(self):
        for yontem, url in [("get", "/api/misafirler/"), ("get", "/api/odalar/"), ("put", "/api/rezervasyonlar/1"),
                            ("delete", "/api/rezervasyonlar/1"), ("post", "/api/konaklamalar/check-in"),
                            ("get", "/api/temizlik/"), ("get", "/api/loglar"), ("post", "/api/oda-tipleri/")]:
            self.assertEqual(self.kod(yontem, url, headers=self.misafir), 403, f"{yontem} {url}")

    def test_resepsiyon_yonetici_uclarinda_403(self):
        for yontem, url in [("delete", "/api/rezervasyonlar/1"), ("delete", "/api/misafirler/1"),
                            ("post", "/api/oda-tipleri/"), ("post", "/api/odalar/"), ("get", "/api/personel/"),
                            ("get", "/api/loglar"), ("get", "/api/raporlar/aylik")]:
            self.assertEqual(self.kod(yontem, url, headers=self.resepsiyon), 403, f"{yontem} {url}")

    def test_herkese_acik_uclar_tokensiz_calisir(self):
        with mock.patch("app.controllers.oda_tipi_controller.service.listele", return_value=[]):
            self.assertEqual(self.kod("get", "/api/oda-tipleri/"), 200)
        with mock.patch("app.controllers.rezervasyon_controller.service.musait_odalar", return_value=[]):
            self.assertEqual(self.kod("get", "/api/rezervasyonlar/musait-odalar?giris=2027-01-01&cikis=2027-01-03"), 200)

    def test_gecersiz_govde_400_ve_500_degil(self):
        r = self.c.post("/api/misafirler/", headers=self.resepsiyon)  # gövdesiz
        self.assertEqual(r.status_code, 400)
        self.assertIn("hata", r.get_json())
        r = self.c.post("/api/rezervasyonlar/", headers=self.resepsiyon, json=[1, 2])
        self.assertEqual(r.status_code, 400)
        r = self.c.patch("/api/rezervasyonlar/1/durum", headers=self.resepsiyon, json={})
        self.assertEqual(r.status_code, 400)

    def test_json_hata_govdeleri(self):
        r = self.c.get("/olmayan/yol")
        self.assertEqual((r.status_code, "hata" in r.get_json()), (404, True))
        r = self.c.put("/api/auth/giris", json={})
        self.assertEqual(r.status_code, 405)

    def test_db_hatalari_dogru_kodlara_eslenir(self):
        def patla(err):
            return mock.patch("app.controllers.oda_tipi_controller.service.listele", side_effect=err)
        beklenen = [(45001, "çakışma", 409), (45002, "kapasite", 400), (1452, "x", 400), (1062, "Duplicate entry for key 'Misafir.eposta'", 409),
                    (1451, "x", 409), (1265, "x", 400), (3819, "x", 400), (2003, "x", 503)]
        for errno, msg, kod in beklenen:
            with patla(mysql.connector.Error(msg, errno)):
                r = self.c.get("/api/oda-tipleri/")
                self.assertEqual(r.status_code, kod, errno)
        # beklenmeyen DB hatası: 500 ve ham mesaj/şema bilgisi SIZMAZ
        with patla(mysql.connector.Error("Unknown column 'gizli_sutun' in 'field list'", 1054)):
            r = self.c.get("/api/oda-tipleri/")
            self.assertEqual(r.status_code, 500)
            self.assertNotIn("gizli_sutun", r.get_data(as_text=True))
        # beklenmeyen Python hatası
        with patla(RuntimeError("iç detay")):
            r = self.c.get("/api/oda-tipleri/")
            self.assertEqual(r.status_code, 500)
            self.assertNotIn("iç detay", r.get_data(as_text=True))

    def test_trigger_mesaji_oldugu_gibi_iletilir(self):
        with mock.patch("app.controllers.oda_tipi_controller.service.listele",
                        side_effect=mysql.connector.Error("Oda bakımda olduğu için rezervasyon yapılamaz.", 45002)):
            r = self.c.get("/api/oda-tipleri/")
            self.assertEqual(r.status_code, 400)
            self.assertIn("bakımda", r.get_json()["hata"])

    def test_turkce_karakter_kacirilmaz(self):
        r = self.c.get("/")
        self.assertIn("Başarıyla", r.get_data(as_text=True))


class ControllerServisUyumTesti(unittest.TestCase):
    """Eski hata: konaklama_controller, serviste olmayan metotları (check_in, hizmetler, gunluk_liste...) çağırıyordu."""

    def test_controllerlarin_cagirdigi_servis_metotlari_var(self):
        from app import controllers
        import importlib
        klasor = os.path.dirname(controllers.__file__)
        eksikler = []
        for dosya in sorted(os.listdir(klasor)):
            if not dosya.endswith("_controller.py"):
                continue
            modul = importlib.import_module(f"app.controllers.{dosya[:-3]}")
            with open(os.path.join(klasor, dosya), encoding="utf8") as f:
                agac = ast.parse(f.read())
            for dugum in ast.walk(agac):
                if (isinstance(dugum, ast.Attribute) and isinstance(dugum.value, ast.Name)
                        and dugum.value.id in ("service", "odeme_service")):
                    nesne = getattr(modul, dugum.value.id)
                    if not hasattr(nesne, dugum.attr):
                        eksikler.append(f"{dosya}: {dugum.value.id}.{dugum.attr}")
        self.assertEqual(eksikler, [])

    def test_tum_api_uclarinin_swagger_dokumani_var(self):
        app = uygulama()
        eksik = []
        for kural in app.url_map.iter_rules():
            if not kural.rule.startswith("/api/"):
                continue
            fn = app.view_functions[kural.endpoint]
            if not fn.__doc__ or "---" not in fn.__doc__ or "tags:" not in fn.__doc__:
                eksik.append(kural.rule)
        self.assertEqual(eksik, [])

    def test_swagger_yaml_gecerli(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML kurulu değil")
        app = uygulama()
        for kural in app.url_map.iter_rules():
            if kural.rule.startswith("/api/"):
                doc = app.view_functions[kural.endpoint].__doc__
                yaml.safe_load(doc.split("---", 1)[1])


if __name__ == "__main__":
    unittest.main()
