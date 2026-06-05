from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import Optional

class Settings(BaseSettings):
    # OKX API Configuration
    OKX_API_KEY: Optional[str] = Field(None, alias="OKX_API_KEY")
    OKX_SECRET_KEY: Optional[str] = Field(None, alias="OKX_SECRET_KEY")
    OKX_PASSPHRASE: Optional[str] = Field(None, alias="OKX_PASSPHRASE")
    
    # Trading Configuration
    SYMBOL: str = "BTC/USDT"
    TIMEFRAME: str = "1m"
    
    # Risk Management Parameters
    ATR_PERIOD: int = 14
    ATR_MULTIPLIER: float = 2.0
    RISK_PER_TRADE: float = 0.01  # 1% risk per trade
    MAX_POSITION_SIZE: float = 0.1 # Max position in BTC
    
    # Bot Settings
    IS_SANDBOX: bool = True
    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

settings = Settings()