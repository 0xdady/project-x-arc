# Project X - Async Crypto Trading Bot (Arc Architecture)

This project is an asynchronous cryptocurrency trading bot developed strictly under the **Arc Architecture Guidelines** and **Dynamic Meta-System** philosophy. It connects to the OKX exchange via WebSockets to process real-time market data and calculate volatility-based dynamic entry/exit signals.

## 🏗️ Architectural Overview

The system is split into highly isolated, modular components (Separation of Concerns):

* **`config/settings.py`**: Configuration management and environment validation using `Pydantic`.
* **`src/exchange.py`**: Asynchronous borsa connection handled via `ccxt.pro` with exponential backoff mechanisms.
* **`src/risk_manager.py`**: Math-only module for ATR (Average True Range) and Dynamic Trailing Stop-Loss calculation.
* **`src/engine.py`**: Dynamic Meta-System signal engine tracking volatility channels (Breakout Strategy).
* **`src/execution.py`**: Risk-adjusted order execution and active position monitoring.

## ⚡ Key Features

* **Asynchronous Engine**: Fully powered by Python's `asyncio` loop for non-blocking performance.
* **Resilience**: Implements `@backoff` decorators to recover from network drops gracefully without killing the bot loop.
* **Dynamic Rule-Set**: Instead of static thresholds, the core system adjusts its bands based on real-time market volatility.