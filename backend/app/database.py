import mysql.connector
from flask import current_app, has_request_context
from flask_jwt_extended import verify_jwt_in_request, get_jwt


def _app_user_ayarla(conn):
    """İstekte geçerli bir JWT varsa kullanıcı adını @app_user oturum değişkenine yazar.
    Böylece IslemLog trigger'ları işlemi yapan kullanıcıyı kaydeder ('SISTEM' yerine)."""
    if not has_request_context():
        return
    try:
        verify_jwt_in_request(optional=True)
        kullanici = (get_jwt() or {}).get("kullanici_adi")
    except Exception:
        kullanici = None
    if kullanici:
        cursor = conn.cursor()
        try:
            cursor.execute("SET @app_user = %s", (kullanici,))
        finally:
            cursor.close()


def get_db_connection():
    """Tüm repository ve servislerin kullandığı tek bağlantı noktası."""
    conn = mysql.connector.connect(
        host=current_app.config["MYSQL_HOST"],
        port=current_app.config["MYSQL_PORT"],
        user=current_app.config["MYSQL_USER"],
        password=current_app.config["MYSQL_PASSWORD"],
        database=current_app.config["MYSQL_DB"],
        charset="utf8mb4",
        collation="utf8mb4_unicode_ci",
        connection_timeout=10,
    )
    try:
        _app_user_ayarla(conn)
    except Exception:
        conn.close()
        raise
    return conn
