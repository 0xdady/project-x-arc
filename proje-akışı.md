# Proje Akışı (Crypto Trade Bot)

1. Veri Beslemesi (Ingestion): OKX WebSocket hattından anlık fiyat ve mum verileri (BTC/ETH) asenkron olarak akar.
2. İşlem Motoru (Meta-System): Gelen veriler sabit kurallarla değil, piyasanın o anki oynaklığına (ATR) göre dinamik olarak analiz edilir.
3. Risk Kontrolü (Risk Manager): Pozisyon büyüklüğü kontrol edilir ve dinamik trailing stop-loss seviyeleri güncellenir.
4. Emir İletimi (Execution): Sinyal onaylandığında OKX API üzerinden emir gönderilir, hata durumunda katlanarak artan bekleme (exponential backoff) devreye girer.