# Kullanılacak Dosya Yapısı

PROJECT X/
├── config/
│   └── settings.py       # API ve Risk parametreleri (Pydantic)
├── src/
│   ├── __init__.py
│   ├── exchange.py       # OKX WebSocket / REST Asenkron Bağlantı
│   ├── engine.py         # Sinyal Üreten Dinamik Meta-System Motoru
│   ├── risk_manager.py   # ATR Tabanlı Dinamik Trailing Stop-Loss
│   └── execution.py      # Asenkron Emir Gönderimi ve Takibi
├── main.py               # Uygulamanın Ana Giriş Noktası (Async Loop)
├── requirements.txt      # Bağımlılıklar
├── proje-akışı.md
├── geliştirme-adımları.md
└── dosya-yapısı.md