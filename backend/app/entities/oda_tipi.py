from app.entities.base_entity import Entity


class OdaTipi(Entity):
    ALANLAR = ("id", "tip_adi", "kapasite", "aciklama", "temel_fiyat")
