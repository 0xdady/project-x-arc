from loguru import logger
from config.settings import settings

class RiskManager:
    """
    Botun risk yönetimi ve dinamik stop-loss işlemlerini yöneten sınıf.
    """
    def __init__(self):
        self.risk_per_trade = settings.RISK_PER_TRADE
        self.max_position_size = settings.MAX_POSITION_SIZE
        self.atr_multiplier = settings.ATR_MULTIPLIER
        self.atr_period = settings.ATR_PERIOD

    def calculate_atr(self, ohlcv):
        """
        OHLCV verisinden Ortalama Gerçek Aralık (ATR) hesaplar.
        ohlcv formatı: [[timestamp, open, high, low, close, volume], ...]
        """
        try:
            if len(ohlcv) < self.atr_period + 1:
                logger.warning("ATR hesaplamak için yeterli veri yok.")
                return None
            
            tr_list = []
            for i in range(1, len(ohlcv)):
                high = ohlcv[i][2]
                low = ohlcv[i][3]
                prev_close = ohlcv[i-1][4]
                
                tr = max(
                    high - low, 
                    abs(high - prev_close), 
                    abs(low - prev_close)
                )
                tr_list.append(tr)
                
            # Basit Hareketli Ortalama (SMA) ile ATR hesaplama
            relevant_tr = tr_list[-self.atr_period:]
            atr = sum(relevant_tr) / len(relevant_tr)
            return atr
        except Exception as e:
            logger.error(f"ATR hesaplanırken hata oluştu: {e}")
            return None

    def calculate_position_size(self, balance, entry_price, stop_loss_price):
        """
        Bakiyeye, giriş fiyatına ve stop-loss mesafesine göre güvenli pozisyon büyüklüğünü hesaplar.
        """
        try:
            risk_amount = balance * self.risk_per_trade
            stop_loss_dist = abs(entry_price - stop_loss_price)
            
            if stop_loss_dist <= 0:
                logger.error("Stop loss mesafesi sıfır veya negatif olamaz.")
                return 0
                
            position_size = risk_amount / stop_loss_dist
            
            # Maksimum pozisyon büyüklüğü kontrolü (Settings'ten gelen limit)
            if position_size > self.max_position_size:
                logger.debug(f"Hesaplanan size ({position_size}) sınırı aşıyor, {self.max_position_size} olarak ayarlandı.")
                position_size = self.max_position_size
                
            return round(position_size, 6) # Sembol hassasiyetine göre ayarlanabilir
        except Exception as e:
            logger.error(f"Pozisyon büyüklüğü hesaplanırken hata: {e}")
            return 0

    def get_initial_stop_loss(self, entry_price, atr, side='buy'):
        """
        ATR tabanlı başlangıç stop-loss seviyesini hesaplar.
        """
        if atr is None:
            return None
            
        offset = atr * self.atr_multiplier
        if side == 'buy':
            return entry_price - offset
        else:
            return entry_price + offset

    def update_trailing_stop(self, current_price, current_stop_loss, atr, side='buy'):
        """
        Piyasa lehine hareket ettikçe stop-loss seviyesini günceller (Trailing Stop).
        """
        if atr is None or current_stop_loss is None:
            return current_stop_loss
            
        offset = atr * self.atr_multiplier
        
        if side == 'buy':
            new_potential_stop = current_price - offset
            # Sadece yukarı doğru taşınır
            if new_potential_stop > current_stop_loss:
                return new_potential_stop
        else: # sell/short
            new_potential_stop = current_price + offset
            # Sadece aşağı doğru taşınır
            if new_potential_stop < current_stop_loss:
                return new_potential_stop
                
        return current_stop_loss