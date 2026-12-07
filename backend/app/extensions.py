from flask_jwt_extended import JWTManager
from flasgger import Swagger

jwt = JWTManager()

SWAGGER_SABLONU = {
    "info": {
        "title": "Otel Rezervasyon ve Konaklama Yönetim Sistemi API",
        "description": "Giriş yapıp dönen access_token değerini 'Authorize' düğmesine 'Bearer <token>' biçiminde girin.",
        "version": "2.0",
    },
    "securityDefinitions": {
        "Bearer": {"type": "apiKey", "name": "Authorization", "in": "header",
                   "description": "JWT. Örnek: Bearer eyJhbGciOi..."}
    },
}
swagger = Swagger(template=SWAGGER_SABLONU)
