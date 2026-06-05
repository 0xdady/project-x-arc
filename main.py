import asyncio
import sys
from loguru import logger
from config.settings import settings
from src.exchange import ExchangeManager
from src.risk_manager import RiskManager
from src.engine import SignalEngine
from src.execution import ExecutionManager

# Loguru format ayarı
logger.remove()
logger.add(sys.stdout, format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{message}</cyan>", level=settings.LOG_LEVEL)

async def main():
    logger.info("🤖 PROJECT X - Dinamik Meta-Sistem Trade Botu Başlatılıyor...")
    
    # 1. Core Modülleri Ayağa Kaldır
    exchange = ExchangeManager()
    risk_manager = RiskManager()
    executor = ExecutionManager(exchange, risk_manager)
    
    # SignalEngine'a mevcut exchange ve risk_manager'ı pasla (Gemini'ın güncellediği gibi)
    engine = SignalEngine(exchange=exchange, risk_manager=risk_manager)
    
    # 2. Sinyal Motoru 'Warm-up' (Geçmiş verileri çekme)
    await engine.initialize()
    engine.is_running = True
    
    logger.success("✅ Tüm modüller bağlandı. Canlı WebSocket veri akışı ve takip döngüsü başlıyor...")
    
    try:
        # 3. Canlı WebSocket Akışını Dinle
        async for candles in exchange.watch_ohlcv(timeframe=settings.TIMEFRAME):
            if not engine.is_running:
                break
                
            # Yeni gelen mum verilerini işle
            for candle in candles:
                engine.process_new_candle(candle)
                
                # Açık pozisyon varsa, anlık kapanış fiyatına ve volatiliteye göre trailing stop kontrol et
                current_price = candle[4]
                atr = risk_manager.calculate_atr(engine.ohlcv_data)
                if executor.active_position and atr:
                    await executor.monitor_position(current_price, atr)
            
            # Sinyal kontrolü yap
            signal_data = engine.check_signals()
            if signal_data:
                signal_type, price, atr = signal_data
                engine.last_signal = signal_type
                logger.warning(f"🚀 [SİNYAL] {signal_type} | Fiyat: {price} | Volatilite (ATR): {atr:.4f}")
                
                # Sinyali işleme sok (Emir gönder veya ters pozisyonu kapat)
                await executor.execute_signal(signal_type, price, atr)
                
    except KeyboardInterrupt:
        logger.info("Bot kullanıcı tarafından durduruluyor...")
    except Exception as e:
        logger.critical(f"Ana döngüde beklenmedik kritik hata: {e}")
    finally:
        # Kapanışta açık WebSocket bağlantılarını temizle
        await exchange.close()
        logger.info("Bot tamamen kapatıldı. Güvenli mod.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Sistem kapatıldı.")