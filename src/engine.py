import asyncio
from loguru import logger
from src.exchange import ExchangeManager
from src.risk_manager import RiskManager
from config.settings import settings

class SignalEngine:
    """
    Dynamic Meta-System Sinyal Motoru.
    
    Bu motor, Exchange'den gelen canlı mum verilerini ve RiskManager'dan gelen 
    ATR verilerini işleyerek teknik sinyaller üretir.
    Felsefe: Volatiliteye (ATR) duyarlı dinamik kanalların kırılımı.
    """
    def __init__(self, exchange=None, risk_manager=None):
        self.exchange = exchange or ExchangeManager()
        self.risk_manager = risk_manager or RiskManager()
        self.ohlcv_data = []
        self.max_data_points = 100
        self.last_signal = None
        self.is_running = False

    async def initialize(self):
        """
        Sinyal motorunu hazırlar. Geçmiş verileri çekerek ATR hesaplaması 
        için gerekli 'warm-up' sürecini tamamlar.
        """
        logger.info(f"{settings.SYMBOL} - {settings.TIMEFRAME} için geçmiş veriler yükleniyor...")
        try:
            # ATR periodundan biraz daha fazla veri çekiyoruz ki SMA ve ATR sağlıklı hesaplansın
            limit = max(settings.ATR_PERIOD * 2, self.max_data_points)
            self.ohlcv_data = await self.exchange.fetch_ohlcv(
                timeframe=settings.TIMEFRAME, 
                limit=limit
            )
            logger.info(f"Sistem hazır. {len(self.ohlcv_data)} mum verisi ile başlandı.")
        except Exception as e:
            logger.error(f"Başlatma hatası: {e}")
            raise

    def process_new_candle(self, candle):
        """
        Yeni gelen mum verisini mevcut verilere entegre eder.
        candle format: [timestamp, open, high, low, close, volume]
        """
        if not self.ohlcv_data:
            self.ohlcv_data.append(candle)
            return

        # Eğer gelen mumun timestamp'i son mum ile aynıysa güncelle, değilse yeni mum olarak ekle
        if candle[0] == self.ohlcv_data[-1][0]:
            self.ohlcv_data[-1] = candle
        else:
            self.ohlcv_data.append(candle)
            logger.debug(f"Yeni mum başladı: {candle[0]}")
            
        # Bellek yönetimi
        if len(self.ohlcv_data) > self.max_data_points:
            self.ohlcv_data.pop(0)

    def calculate_channels(self, atr):
        """
        Basit Hareketli Ortalama ve ATR kullanarak dinamik kanalları hesaplar.
        """
        if len(self.ohlcv_data) < settings.ATR_PERIOD:
            return None, None, None

        # Son 'ATR_PERIOD' kadar mumun kapanış fiyatlarının ortalaması (SMA)
        recent_closes = [m[4] for m in self.ohlcv_data[-settings.ATR_PERIOD:]]
        sma = sum(recent_closes) / len(recent_closes)

        upper_channel = sma + (atr * settings.ATR_MULTIPLIER)
        lower_channel = sma - (atr * settings.ATR_MULTIPLIER)
        
        return sma, upper_channel, lower_channel

    def check_signals(self):
        """
        Fiyatın dinamik ATR kanallarını kırıp kırmadığını kontrol eder.
        """
        atr = self.risk_manager.calculate_atr(self.ohlcv_data)
        if atr is None:
            return None

        sma, upper, lower = self.calculate_channels(atr)
        if sma is None:
            return None

        current_close = self.ohlcv_data[-1][4]

        # Sinyal Mantığı: Breakout
        if current_close > upper and self.last_signal != "BUY":
            return "BUY", current_close, atr
        elif current_close < lower and self.last_signal != "SELL":
            return "SELL", current_close, atr
        
        return None

    async def run(self):
        """
        Ana döngü. WebSocket üzerinden verileri dinler ve sinyal üretir.
        """
        await self.initialize()
        self.is_running = True
        
        logger.info("Canlı sinyal motoru aktif edildi. Veriler dinleniyor...")
        
        try:
            async for candles in self.exchange.watch_ohlcv(timeframe=settings.TIMEFRAME):
                if not self.is_running:
                    break
                    
                for candle in candles:
                    self.process_new_candle(candle)
                
                signal_data = self.check_signals()
                if signal_data:
                    type, price, atr = signal_data
                    self.last_signal = type
                    logger.warning(f"🚀 [SİNYAL] {type} | Fiyat: {price} | Volatilite (ATR): {atr:.4f}")
                    
        except Exception as e:
            logger.error(f"Motor döngüsünde kritik hata: {e}")
        finally:
            await self.exchange.close()

    def stop(self):
        self.is_running = False
        logger.info("Motor durduruluyor...")

if __name__ == "__main__":
    engine = SignalEngine()
    try:
        asyncio.run(engine.run())
    except KeyboardInterrupt:
        engine.stop()