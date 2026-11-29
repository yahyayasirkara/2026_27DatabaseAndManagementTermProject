class AppError(Exception):
    def __init__(self, mesaj, durum_kodu=400):
        super().__init__(mesaj)
        self.mesaj = mesaj
        self.durum_kodu = durum_kodu
        