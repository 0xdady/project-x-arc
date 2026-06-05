from loguru import logger
from src.exchange import ExchangeManager
from src.risk_manager import RiskManager
from config.settings import settings

class ExecutionManager:
    """
    Sinyalleri gerçek emirlere dönüştüren ve pozisyon takibi yapan sınıf.
    """
    def __init__(self, exchange: ExchangeManager, risk_manager: RiskManager):
        self.exchange = exchange
        self.risk_manager = risk_manager
        self.active_position = None  # Basitlik için tek yönlü tek pozisyon

    async def get_balance(self, currency='USDT'):
        """Hesaptaki kullanılabilir bakiyeyi çeker."""
        try:
            # ccxt instance'ı üzerinden bakiye sorgulama
            balance_info = await self.exchange.exchange.fetch_balance()
            free_balance = balance_info.get('free', {}).get(currency, 0)
            return free_balance
        except Exception as e:
            logger.error(f"Bakiye bilgisi alınamadı: {e}")
            return 0

    async def execute_signal(self, signal_type, entry_price, atr):
        """
        Gelen sinyale göre risk hesaplaması yapar ve emri iletir.
        """
        if self.active_position:
            # Strateji gereği ters sinyal gelirse mevcut pozisyonu kapatabiliriz
            if self.active_position['side'] != signal_type:
                logger.info(f"Ters sinyal ({signal_type}) alındı. Mevcut pozisyon kapatılıyor.")
                await self.close_position()
            else:
                logger.debug("Zaten aynı yönde bir pozisyon var, yeni işlem açılmıyor.")
                return

        # Bakiye ve Risk Kontrolü
        balance = await self.get_balance()
        if balance <= 0:
            logger.error("Yetersiz bakiye! İşlem açılamıyor.")
            return

        # Stop-loss ve Pozisyon Büyüklüğü Hesaplama
        stop_loss_price = self.risk_manager.get_initial_stop_loss(entry_price, atr, side=signal_type.lower())
        amount = self.risk_manager.calculate_position_size(balance, entry_price, stop_loss_price)

        if amount <= 0:
            logger.warning("Hesaplanan pozisyon büyüklüğü geçersiz (0).")
            return

        logger.info(f"🚀 Emir Gönderiliyor: {signal_type} | Miktar: {amount} | SL: {stop_loss_price:.2f}")

        try:
            side = 'buy' if signal_type == 'BUY' else 'sell'
            order = await self.exchange.create_order(
                side=side,
                type='market',
                amount=amount
            )

            self.active_position = {
                'side': signal_type,
                'entry_price': entry_price,
                'amount': amount,
                'stop_loss': stop_loss_price,
                'id': order.get('id', 'unknown')
            }
            logger.success(f"✅ İşlem Başarılı: {signal_type} {amount} {settings.SYMBOL}")

        except Exception as e:
            logger.error(f"Emir iletimi başarısız: {e}")

    async def monitor_position(self, current_price, atr):
        """
        Açık pozisyonu izler ve trailing stop güncellemesi yapar.
        """
        if not self.active_position:
            return

        # Trailing stop güncelleme mantığı
        old_sl = self.active_position['stop_loss']
        new_sl = self.risk_manager.update_trailing_stop(
            current_price,
            old_sl,
            atr,
            side=self.active_position['side'].lower()
        )

        if new_sl != old_sl:
            self.active_position['stop_loss'] = new_sl
            logger.info(f"🔄 Trailing Stop Güncellendi: {new_sl:.2f}")

        # Stop-loss kontrolü
        is_stop_hit = False
        if self.active_position['side'] == 'BUY' and current_price <= self.active_position['stop_loss']:
            is_stop_hit = True
        elif self.active_position['side'] == 'SELL' and current_price >= self.active_position['stop_loss']:
            is_stop_hit = True

        if is_stop_hit:
            logger.warning(f"🛑 Stop-Loss Tetiklendi! Fiyat: {current_price} | SL: {self.active_position['stop_loss']}")
            await self.close_position()

    async def close_position(self):
        """Mevcut pozisyonu piyasa fiyatından kapatır."""
        if not self.active_position:
            return

        try:
            side = 'sell' if self.active_position['side'] == 'BUY' else 'buy'
            amount = self.active_position['amount']
            
            logger.info(f"Pozisyon kapatılıyor: {side} {amount}")
            await self.exchange.create_order(
                side=side,
                type='market',
                amount=amount
            )
            
            logger.success(f"🏁 Pozisyon başarıyla kapatıldı.")
            self.active_position = None
        except Exception as e:
            logger.error(f"Pozisyon kapatılırken hata: {e}")