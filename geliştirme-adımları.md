# Geliştirme Adımları

- Adım 1: Python sanal ortamının (venv) kurulması ve `ccxt.pro`, `pydantic`, `loguru` kütüphanelerinin yüklenmesi.
- Adım 2: `config/settings.py` içinde API anahtarları ve risk parametrelerinin pydantic ile doğrulanması.
- Adım 3: `src/exchange.py` modülünde OKX asenkron bağlantısının ve hata yakalama (backoff) yapısının kurulması.
- Adım 4: `src/risk_manager.py` içinde dinamik iz süren stop (trailing stop-loss) algoritmasının yazılması.
- Adım 5: `src/engine.py` ve `src/execution.py` birleştirilerek `main.py` üzerinden botun asenkron döngüde başlatılması.