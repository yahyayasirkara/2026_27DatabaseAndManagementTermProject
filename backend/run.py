import os
import sys

# app modülünün bulunabilmesi için backend yolunu sisteme ekliyoruz
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app import create_app

app = create_app()

if __name__ == '__main__':
    # Hata ayıklama modu güvenlik riski taşır; yalnızca geliştirmede FLASK_DEBUG=1 ile açın.
    app.run(debug=os.getenv("FLASK_DEBUG") == "1")
