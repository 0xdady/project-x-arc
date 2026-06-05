import ccxt.pro as ccxt
import backoff
import asyncio
from loguru import logger
from config.settings import settings

class ExchangeManager:
    def __init__(self):
        self.exchange_id = 'okx'
        self.symbol = settings.SYMBOL
        self.params = {
            'apiKey': settings.OKX_API_KEY,
            'secret': settings.OKX_SECRET_KEY,
            'password': settings.OKX_PASSPHRASE,
            'enableRateLimit': True,
        }
        
        # Testnet (Sandbox) ayarı
        if settings.IS_SANDBOX:
            self.exchange = getattr(ccxt, self.exchange_id)(self.params)
            self.exchange.set_sandbox_mode(True)
        else:
            self.exchange = getattr(ccxt, self.exchange_id)(self.params)

    @backoff.on_exception(backoff.expo, (ccxt.NetworkError, ccxt.ExchangeError), max_tries=5)
    async def fetch_ohlcv(self, timeframe='1m', limit=100):
        """REST API üzerinden geçmiş mum verilerini çeker."""
        try:
            ohlcv = await self.exchange.fetch_ohlcv(self.symbol, timeframe, limit=limit)
            return ohlcv
        except Exception as e:
            logger.error(f"OHLCV verisi çekilirken hata oluştu: {e}")
            raise

    @backoff.on_exception(backoff.expo, (ccxt.NetworkError, ccxt.ExchangeError))
    async def watch_ticker(self):
        """WebSocket üzerinden anlık fiyat verilerini izler."""
        while True:
            try:
                ticker = await self.exchange.watch_ticker(self.symbol)
                yield ticker
            except Exception as e:
                logger.error(f"Ticker izlenirken hata: {e}")
                await asyncio.sleep(5) # Hata durumunda kısa bir bekleme

    @backoff.on_exception(backoff.expo, (ccxt.NetworkError, ccxt.ExchangeError))
    async def watch_ohlcv(self, timeframe='1m'):
        """WebSocket üzerinden anlık mum verilerini izler."""
        while True:
            try:
                candles = await self.exchange.watch_ohlcv(self.symbol, timeframe)
                yield candles
            except Exception as e:
                logger.error(f"Mum verisi izlenirken hata: {e}")
                await asyncio.sleep(5)

    async def close(self):
        """Bağlantıyı güvenli bir şekilde kapatır."""
        await self.exchange.close()
        logger.info("OKX bağlantısı kapatıldı.")

    async def create_order(self, side, type, amount, price=None, params={}):
        """Asenkron emir gönderimi."""
        try:
            order = await self.exchange.create_order(self.symbol, type, side, amount, price, params)
            logger.info(f"Emir başarıyla gönderildi: {order['id']}")
            return order
        except Exception as e:
            logger.error(f"Emir gönderilirken hata: {e}")
            raise