import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

# JWT anahtarı .env içinde tanımlı değilse her açılışta rastgele bir anahtar üretilir
# (güvenli ama sunucu yeniden başlayınca mevcut token'lar geçersiz olur). Üretimde mutlaka .env'ye yazın.
_JWT_ANAHTAR_TANIMLI = bool(os.getenv("JWT_SECRET_KEY"))


class Config:
    MYSQL_HOST = os.getenv("DB_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("DB_PORT", "3306"))
    MYSQL_USER = os.getenv("DB_USER", "root")
    MYSQL_PASSWORD = os.getenv("DB_PASSWORD", "")
    # schema.sql veri tabanını "Otel_DB" adıyla oluşturur (Linux'ta büyük/küçük harf duyarlıdır)
    MYSQL_DB = os.getenv("DB_NAME", "Otel_DB")

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_hex(32)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_EXPIRES_MINUTES", "480")))
    JWT_ANAHTAR_TANIMLI = _JWT_ANAHTAR_TANIMLI

    # Giriş denemesi sınırı: GIRIS_DENEME_SINIRI başarısız denemeden sonra GIRIS_KILIT_DAKIKA dakika beklenir
    GIRIS_DENEME_SINIRI = int(os.getenv("GIRIS_DENEME_SINIRI", "5"))
    GIRIS_KILIT_DAKIKA = int(os.getenv("GIRIS_KILIT_DAKIKA", "15"))
