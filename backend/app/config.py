import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

_JWT_ANAHTAR_TANIMLI = bool(os.getenv("JWT_SECRET_KEY"))


class Config:
    MYSQL_HOST = os.getenv("DB_HOST", "localhost")
    MYSQL_PORT = int(os.getenv("DB_PORT", "3306"))
    MYSQL_USER = os.getenv("DB_USER", "root")
    MYSQL_PASSWORD = os.getenv("DB_PASSWORD", "")
    MYSQL_DB = os.getenv("DB_NAME", "Otel_DB")

    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY") or secrets.token_hex(32)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_EXPIRES_MINUTES", "480")))
    JWT_ANAHTAR_TANIMLI = _JWT_ANAHTAR_TANIMLI

    GIRIS_DENEME_SINIRI = int(os.getenv("GIRIS_DENEME_SINIRI", "5"))
    GIRIS_KILIT_DAKIKA = int(os.getenv("GIRIS_KILIT_DAKIKA", "15"))
