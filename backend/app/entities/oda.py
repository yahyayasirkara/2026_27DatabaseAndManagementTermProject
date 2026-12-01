from app.entities.base_entity import Entity


class Oda(Entity):
    ALANLAR = ("id", "oda_numarasi", "kat", "oda_tipi_id", "durum", "tip_adi", "kapasite", "temel_fiyat")
    OPSIYONEL = ("tip_adi", "kapasite", "temel_fiyat")
    VARSAYILAN = {"durum": "boş"}
