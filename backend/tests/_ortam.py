"""Test ortamı: gerçek paketler (mysql-connector, flask-jwt-extended, flasgger) kuruluysa onları kullanır;
kurulu değilse yalnızca testler için hafif taklitlerini (stub) devreye alır. MySQL sunucusu GEREKMEZ."""
import os
import sys
import types
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))


def _mysql_stub():
    try:
        import mysql.connector  # noqa: F401
        return
    except ImportError:
        pass
    mysql = types.ModuleType("mysql")
    connector = types.ModuleType("mysql.connector")

    class Error(Exception):
        def __init__(self, msg=None, errno=None, sqlstate=None):
            super().__init__(msg)
            self.msg, self.errno = msg, errno

    def connect(*a, **k):
        raise Error("stub: gerçek bağlantı yok", 2003)

    connector.Error, connector.connect = Error, connect
    mysql.connector = connector
    sys.modules["mysql"], sys.modules["mysql.connector"] = mysql, connector


def _jwt_stub():
    try:
        import flask_jwt_extended  # noqa: F401
        return
    except ImportError:
        pass
    import jwt as pyjwt
    from flask import request, g, current_app

    mod = types.ModuleType("flask_jwt_extended")

    class NoAuth(Exception):
        pass

    class Invalid(Exception):
        pass

    class Expired(Exception):
        pass

    class JWTManager:
        def __init__(self, app=None):
            self._un = self._inv = self._exp = None

        def init_app(self, app):
            app.errorhandler(NoAuth)(lambda e: self._un(str(e)))
            app.errorhandler(Invalid)(lambda e: self._inv(str(e)))
            app.errorhandler(Expired)(lambda e: self._exp({}, {}))

        def unauthorized_loader(self, fn):
            self._un = fn
            return fn

        def invalid_token_loader(self, fn):
            self._inv = fn
            return fn

        def expired_token_loader(self, fn):
            self._exp = fn
            return fn

    def create_access_token(identity, additional_claims=None):
        sure = current_app.config.get("JWT_ACCESS_TOKEN_EXPIRES", timedelta(minutes=15))
        yuk = {"sub": identity, "exp": datetime.now(timezone.utc) + sure, **(additional_claims or {})}
        return pyjwt.encode(yuk, current_app.config["JWT_SECRET_KEY"], algorithm="HS256")

    def verify_jwt_in_request(optional=False):
        baslik = request.headers.get("Authorization", "")
        if not baslik.startswith("Bearer "):
            if optional:
                g._jwt = {}
                return
            raise NoAuth("Missing Authorization Header")
        try:
            g._jwt = pyjwt.decode(baslik[7:], current_app.config["JWT_SECRET_KEY"], algorithms=["HS256"])
        except pyjwt.ExpiredSignatureError:
            raise Expired()
        except pyjwt.PyJWTError as e:
            raise Invalid(str(e))

    mod.JWTManager, mod.create_access_token = JWTManager, create_access_token
    mod.verify_jwt_in_request = verify_jwt_in_request
    mod.get_jwt = lambda: getattr(g, "_jwt", {})
    mod.get_jwt_identity = lambda: getattr(g, "_jwt", {}).get("sub")
    sys.modules["flask_jwt_extended"] = mod


def _flasgger_stub():
    try:
        import flasgger  # noqa: F401
        return
    except ImportError:
        pass
    mod = types.ModuleType("flasgger")

    class Swagger:
        def __init__(self, *a, **k):
            pass

        def init_app(self, app):
            pass

    mod.Swagger = Swagger
    sys.modules["flasgger"] = mod


_mysql_stub()
_jwt_stub()
_flasgger_stub()

from app import create_app  # noqa: E402
from app.config import Config  # noqa: E402


class TestConfig(Config):
    TESTING = True
    JWT_SECRET_KEY = "test-anahtari-test-anahtari-12345678"
    JWT_ANAHTAR_TANIMLI = True
    GIRIS_DENEME_SINIRI = 3


def uygulama():
    return create_app(TestConfig)


def token_al(app, rol, kullanici_id=1, misafir_id=None, personel_id=None, ad="test"):
    from flask_jwt_extended import create_access_token
    with app.app_context():
        return create_access_token(identity=str(kullanici_id), additional_claims={
            "kullanici_adi": ad, "rol": rol, "misafir_id": misafir_id, "personel_id": personel_id})


def baslik(token):
    return {"Authorization": f"Bearer {token}"}


class SahteImlec:
    """Sorgu metnine göre hazır sonuç döndüren sahte DB imleci."""

    def __init__(self, kurallar, kayit):
        self.kurallar, self.kayit = kurallar, kayit
        self._sonuc, self.lastrowid, self.rowcount = [], 0, 1

    def execute(self, sorgu, params=None):
        q = " ".join(sorgu.split()).lower()
        self.kayit.append((q, params))
        self._sonuc = []
        if q.startswith("insert"):
            self.lastrowid = 77
        for anahtar, cevap in self.kurallar:
            if anahtar in q:
                self._sonuc = cevap(params) if callable(cevap) else cevap
                break

    def fetchone(self):
        return self._sonuc[0] if self._sonuc else None

    def fetchall(self):
        return list(self._sonuc)

    def callproc(self, ad, args=None):
        self.kayit.append(("callproc " + ad, args))
        return args

    def stored_results(self):
        return []

    def close(self):
        pass


class SahteBaglanti:
    def __init__(self, kurallar):
        self.kayit, self.kurallar, self.commit_sayisi, self.rollback_sayisi = [], kurallar, 0, 0

    def cursor(self, *a, **k):
        return SahteImlec(self.kurallar, self.kayit)

    def commit(self):
        self.commit_sayisi += 1

    def rollback(self):
        self.rollback_sayisi += 1

    def close(self):
        pass

    def sorgular(self):
        return [q for q, _ in self.kayit]
