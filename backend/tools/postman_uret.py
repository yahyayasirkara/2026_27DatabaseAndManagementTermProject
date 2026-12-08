"""Swagger docstring'lerinden Postman Collection v2.1 üretir:  python tools/postman_uret.py ../docs/postman_collection.json
Koleksiyondaki 'Giriş' isteği access_token değerini {{token}} değişkenine otomatik kaydeder."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
try:
    from app import create_app
    app = create_app()
except ImportError:                      # paketler kurulu değilse test taklitleriyle de çalışır
    from tests import _ortam
    app = _ortam.uygulama()

import yaml

ORNEK = {"string": "metin", "integer": 1, "number": 100, "boolean": True}


def govde_ornegi(ozellikler):
    return {ad: (o.get("example", ORNEK.get(o.get("type"), "")) if isinstance(o, dict) else o)
            for ad, o in ozellikler.items()}


def ana():
    klasorler = {}
    for kural in sorted(app.url_map.iter_rules(), key=lambda k: k.rule):
        if not kural.rule.startswith("/api/"):
            continue
        fn = app.view_functions[kural.endpoint]
        doc = fn.__doc__ or ""
        baslik, _, yaml_metni = doc.partition("---")
        spec = yaml.safe_load(yaml_metni) or {}
        etiket = (spec.get("tags") or ["Diğer"])[0]
        yol = kural.rule
        for arg in kural.arguments:
            yol = yol.replace(f"<int:{arg}>", f"{{{{{arg}}}}}")
        for yontem in sorted(kural.methods - {"HEAD", "OPTIONS"}):
            istek = {
                "method": yontem,
                "header": [{"key": "Content-Type", "value": "application/json"}],
                "url": {"raw": "{{base_url}}" + yol, "host": ["{{base_url}}"], "path": yol.strip("/").split("/")},
            }
            if spec.get("security"):
                istek["auth"] = {"type": "bearer", "bearer": [{"key": "token", "value": "{{token}}", "type": "string"}]}
            for p in spec.get("parameters", []):
                if p.get("in") == "body":
                    istek["body"] = {"mode": "raw", "raw": json.dumps(
                        govde_ornegi(p.get("schema", {}).get("properties", {})), ensure_ascii=False, indent=2)}
            ogeler = {"name": baslik.strip().split(".")[0] or kural.rule, "request": istek}
            if yol == "/api/auth/giris":
                ogeler["event"] = [{"listen": "test", "script": {"type": "text/javascript", "exec": [
                    "pm.collectionVariables.set('token', pm.response.json().access_token);"]}}]
            klasorler.setdefault(etiket, []).append(ogeler)
    return {
        "info": {"name": "Otel Rezervasyon Sistemi API", "schema":
                 "https://schema.getpostman.com/json/collection/v2.1.0/collection.json"},
        "variable": [{"key": "base_url", "value": "http://127.0.0.1:5000"}, {"key": "token", "value": ""}],
        "item": [{"name": ad, "item": ogeler} for ad, ogeler in klasorler.items()],
    }


if __name__ == "__main__":
    hedef = sys.argv[1] if len(sys.argv) > 1 else "postman_collection.json"
    with open(hedef, "w", encoding="utf8") as f:
        json.dump(ana(), f, ensure_ascii=False, indent=2)
    print("Yazıldı:", hedef)
