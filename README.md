# Trading Analysis System

Ein umfassendes Python-basiertes Trading Analysis System für technische Analyse von Finanzmärkten mit PostgreSQL-Datenbank, Multiprocessing und Web-Dashboard.

## 🚀 Features

### System-Architektur
- **PostgreSQL Datenbank** mit Connection Pooling (Remote/Local)
- **3-Phasen Pipeline**: Pivot Detection → Technical Indicators → Confluence Analysis
- **Multiprocessing** für parallele Berechnung (5-8x Speedup)
- **19+ Technical Indicator Module** inkl. EMAs, Bollinger Bands, RSI, Fibonacci, etc.
- **Auto-Migration** für Schema-Updates
- **Line Storage System** (Trendlinien als Slope/Intercept statt Arrays)

### Technical Indicators
1. **Moving Averages**: EMA/SMA (5, 9, 12, 13, 20, 50, 200)
2. **Bollinger Bands** (Upper/Middle/Lower + Width)
3. **RSI** mit Bollinger Bändern
4. **MACD** (Line, Signal, Histogram)
5. **Stochastic Oscillator** (%K, %D)
6. **ATR** (Average True Range)
7. **VWAP** (Volume Weighted Average Price)
8. **Volume Indicators** (OBV, A/D Line, Volume Momentum)
9. **Fibonacci Retracements & Extensions**
10. **Regression Channels** (Linear + Parallel)
11. **Volume Profile & POC** (Point of Control)
12. **Andrew's Pitchfork** (3 Varianten: Standard, Schiff, Modified Schiff)
13. **Gap Detection** & Tracking
14. **Support/Resistance Clusters** (DBSCAN)
15. **Chart Patterns** (Flags, Triangles, Wedges)
16. **Weighted Trendlines** (Polyfit)
17. **Ichimoku Cloud**
18. **Pivot Points** (Traditional, Fibonacci, Camarilla)
19. **Custom Volume Indicators**

### Web Dashboard
- **Streamlit Dashboard** für interaktive Visualisierung
- **Flask REST API** für Daten-Export und Pipeline-Control
- **Candlestick Charts** mit technischen Indikatoren
- **Top Trading Setups** basierend auf Confluence-Score
- **Real-time Pipeline Status**

## 📋 Anforderungen

### Software
- Python 3.8+
- PostgreSQL 12+
- 4+ CPU Cores empfohlen

### Python Packages
```bash
pip install -r requirements.txt
```

Hauptabhängigkeiten:
- pandas, numpy, scipy
- psycopg2-binary
- scikit-learn
- yfinance
- flask, flask-cors
- streamlit, plotly
- matplotlib

## 🔧 Installation

### 1. Repository Setup
```bash
git clone <repository-url>
cd Trading
```

### 2. Virtual Environment (empfohlen)
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/Mac
source venv/bin/activate
```

### 3. Dependencies installieren
```bash
pip install -r requirements.txt
```

### 4. Datenbank konfigurieren

Erstelle eine `.env` Datei oder setze Umgebungsvariablen:

```bash
# Remote Database (QNAP NAS)
DB_HOST=192.168.178.74
DB_PORT=5432
DB_NAME=trading_v2
DB_USER=postgres
DB_PASSWORD=trading_2024

# Local Database (optional)
LOCAL_DB_HOST=localhost
LOCAL_DB_PORT=5432
LOCAL_DB_NAME=trading_local
LOCAL_DB_USER=postgres
LOCAL_DB_PASSWORD=postgres
```

### 5. Setup verifizieren
```bash
python verify_setup.py
```

## 🏃 Quick Start

### Windows
```cmd
# Pipeline ausführen
run_migration_and_pipeline.bat

# Dashboard starten
start_dashboard.bat

# Tests ausführen
run_tests.bat

# Datenbank synchronisieren
sync_databases.bat
```

### Linux/Mac
```bash
# Setup verifizieren
python verify_setup.py

# Pipeline ausführen (Test mit Top 10)
python run_full_pipeline.py --config config_top10.csv --workers 4

# Dashboard starten
streamlit run streamlit_dashboard.py

# Flask API starten
python dashboard_backend.py

# Tests ausführen
python test_upgrades.py
```

## 📊 Verzeichnisstruktur

```
Trading/
├── berechnungen_db/           # Pipeline-Module
│   ├── 01_01_find_pivots_db.py
│   ├── 01_02_analyze_trend_and_pivots_db.py
│   ├── phase2_indicators_db.py
│   └── phase3_confluence_db.py
├── berechnungen_py/           # Indicator-Module
│   ├── 02_add_emas.py
│   ├── 04_add_bollinger_bands.py
│   ├── 05_add_rsi.py
│   ├── 10_fibonacci_engine.py
│   ├── 13_andrews_pitchfork.py
│   └── ... (19+ Module)
├── logs/                      # Log-Dateien
│   ├── pipeline_progress.log
│   ├── pipeline_status.txt
│   └── phase2_results.csv
├── data/                      # Daten-Export
├── db_utils.py               # Datenbank-Utilities
├── run_full_pipeline.py      # Pipeline Orchestrator
├── sync_local_db.py          # DB-Synchronisation
├── dashboard_backend.py      # Flask API
├── streamlit_dashboard.py    # Streamlit UI
├── config.csv               # Ticker/Timeframe Config (Full)
├── config_top10.csv         # Test Config (Top 10)
├── requirements.txt
└── README.md
```

## 🔄 Pipeline Workflow

### Phase 1.1: Pivot Detection
```bash
python berechnungen_db/01_01_find_pivots_db.py --config config_top10.csv
```
- Findet Swing Highs/Lows mit `scipy.signal.find_peaks`
- Identifiziert Major Pivots basierend auf Stärke
- Speichert in `pivots` Tabelle

### Phase 1.2: Trend Analysis
```bash
python berechnungen_db/01_02_analyze_trend_and_pivots_db.py --config config_top10.csv
```
- Trend-Erkennung mit Linear Regression
- Swing Structure Analysis (Higher Highs, Lower Lows)
- Support/Resistance Level Clustering

### Phase 2: Technical Indicators (Multiprocessing)
```bash
python berechnungen_db/phase2_indicators_db.py --config config_top10.csv --workers 8
```
- Lädt alle 19 Indicator-Module dynamisch
- Parallele Berechnung auf allen CPU-Cores
- Live Progress Tracking mit ETA
- Speichert in `indicators` Tabelle

**Performance:**
- Sequential: ~6.9 Stunden
- Multiprocessing (8 Cores): ~1-2 Stunden (5-8x Speedup)

### Phase 3: Confluence Analysis
```bash
python berechnungen_db/phase3_confluence_db.py --config config_top10.csv
```
- Berechnet Confluence-Scores aus mehreren Indikatoren
- Identifiziert High-Probability Setups
- Klassifiziert Setup-Qualität (excellent, good, moderate)

### Full Pipeline
```bash
# Test mit Top 10 Tickers
python run_full_pipeline.py --config config_top10.csv --workers 4

# Full S&P 500 (498 Tickers)
python run_full_pipeline.py --config config.csv --workers 8 --full

# Nur Phase 2 & 3 (Skip 1.1, 1.2)
python run_full_pipeline.py --skip 1.1 1.2 --workers 4
```

## 🎯 Verwendung

### 1. Daten-Import (yfinance)
```python
import yfinance as yf
import db_utils

# Download OHLCV data
ticker = yf.Ticker("AAPL")
df = ticker.history(period="2y", interval="1d")

# Save to database
df_reset = df.reset_index()
df_reset['ticker'] = 'AAPL'
df_reset['timeframe'] = '1d'
db_utils.df_to_postgres(
    df_reset[['ticker', 'timeframe', 'Date', 'Open', 'High', 'Low', 'Close', 'Volume']],
    'ohlcv',
    conflict_columns=['ticker', 'timeframe', 'Date']
)
```

### 2. Dashboard verwenden

**Streamlit Dashboard:**
```bash
streamlit run streamlit_dashboard.py
```
- Öffnet Browser auf `http://localhost:8501`
- Interaktive Charts mit technischen Indikatoren
- Top Trading Setups
- Database Statistics

**Flask API:**
```bash
python dashboard_backend.py
```
API Endpoints:
- `GET /api/stats` - Pipeline-Statistiken
- `GET /api/tickers` - Ticker-Liste
- `GET /api/ticker/<ticker>/<timeframe>/ohlcv` - OHLCV Daten
- `GET /api/ticker/<ticker>/<timeframe>/indicators` - Indikatoren
- `GET /api/top_setups` - Top Trading Setups
- `GET /api/export/<format>` - CSV/JSON Export
- `POST /api/pipeline/run` - Pipeline starten

### 3. Datenbank-Synchronisation

```bash
# Status prüfen
python sync_local_db.py --status

# Full Sync (Remote → Local)
python sync_local_db.py --full

# Incremental Sync (letzte 24h)
python sync_local_db.py --incremental --lookback 24

# Umgekehrte Sync (Local → Remote)
python sync_local_db.py --full --direction local_to_remote
```

## 📈 Performance-Optimierung

### Multiprocessing
Das System nutzt `ProcessPoolExecutor` für parallele Berechnung:

```python
# Auto-detect CPU cores
from multiprocessing import cpu_count
workers = cpu_count()  # z.B. 8

# Start Phase 2 mit Multiprocessing
python berechnungen_db/phase2_indicators_db.py --workers 8
```

**Benchmark (498 Tickers × 5 Timeframes):**
- 1 Worker: ~6.9 Stunden
- 4 Workers: ~2-3 Stunden
- 8 Workers: ~1-2 Stunden

### Line Storage System
Trendlinien werden als Slope/Intercept gespeichert statt kompletter Arrays:

```python
# Statt: trendline = [price1, price2, ..., priceN]  # 200 Werte
# Jetzt: slope, intercept = 0.5, 100.0              # 2 Werte

# On-the-fly Berechnung bei Bedarf
def calculate_trendline(slope, intercept, x_values):
    return slope * x_values + intercept
```

**Vorteile:**
- 55% Reduktion der Spaltenanzahl
- Historische Gültigkeit mit `valid_from`/`valid_to`
- Extrapolation möglich

### Incremental Updates
```python
# Nur neue Bars berechnen (statt Full Recalculation)
python run_full_pipeline.py --config config.csv --workers 8

# Lookback für Kontext (500 Bars)
lookback_bars = 500
```

## 🧪 Testing

### Unit Tests
```bash
python test_upgrades.py
```

Tests:
- Datenbank-Verbindung (Remote/Local)
- Tabellen-Erstellung & Migration
- Indicator-Module (EMAs, RSI, Bollinger Bands, etc.)
- Multiprocessing (ProcessPoolExecutor)
- Line Storage System
- Performance Benchmarks

### Setup Verification
```bash
python verify_setup.py
```

Prüft:
- Python Version (3.8+)
- Dependencies (pandas, numpy, psycopg2, etc.)
- Datenbank-Verbindung
- Verzeichnisstruktur
- Config-Dateien
- Multiprocessing-Fähigkeit

## 📝 Konfiguration

### config.csv
```csv
ticker,timeframe
AAPL,1mo
AAPL,1wk
AAPL,1d
AAPL,4h
AAPL,1h
MSFT,1mo
...
```

### Timeframes
- `1mo`: Monatlich
- `1wk`: Wöchentlich
- `1d`: Täglich
- `4h`: 4-Stunden
- `1h`: 1-Stunde

### Indicator Parameters
Jedes Indicator-Modul hat konfigurierbare Parameter:

```python
# berechnungen_py/04_add_bollinger_bands.py
def calculate(df, period=20, std_dev=2):
    ...

# berechnungen_py/05_add_rsi.py
def calculate(df, rsi_period=14, bb_period=20):
    ...
```

## 🐛 Troubleshooting

### Datenbank-Verbindung schlägt fehl
```bash
# Prüfe Verbindung
python verify_setup.py

# Teste manuell
python db_utils.py
```

### Multiprocessing funktioniert nicht
- Windows: Stelle sicher, dass `if __name__ == '__main__':` verwendet wird
- Linux: Prüfe `ulimit -u` (Max User Processes)

### Fehlende Spalten in Datenbank
```python
# Auto-Migration läuft automatisch, aber manuell:
from berechnungen_py import add_emas
columns = add_emas.get_column_definitions()
db_utils.add_columns_if_missing('indicators', columns)
```

### Pipeline hängt/langsam
- Reduziere `--workers` (z.B. von 8 auf 4)
- Prüfe DB-Performance
- Nutze `--config config_top10.csv` für Tests

## 🔐 Security

### Database Credentials
**NIEMALS** Credentials in Code committen!

Verwende:
1. **Environment Variables** (`.env` Datei)
2. **Secrets Manager** (AWS Secrets, Azure Key Vault)
3. **Config File** (außerhalb Git, `.gitignore`)

### .gitignore
```
.env
*.log
logs/
data/
__pycache__/
*.pyc
venv/
```

## 📄 License

MIT License - siehe LICENSE Datei für Details

## 👥 Contributors

- System Design & Implementation: Trading Analysis Team
- Technical Indicators: Based on TradingView/TA-Lib Standards
- Database Architecture: PostgreSQL Best Practices

## 📞 Support

Bei Fragen oder Problemen:
1. Check `logs/pipeline_progress.log` für Details
2. Führe `python verify_setup.py` aus
3. Prüfe `logs/pipeline_errors.log`
4. Öffne ein Issue im Repository

## 🚧 Roadmap

### Geplante Features
- [ ] Real-time Data Feeds (WebSocket)
- [ ] Machine Learning Predictions
- [ ] Backtesting Engine
- [ ] Alert System (Email/Telegram)
- [ ] Mobile App (React Native)
- [ ] Cloud Deployment (Docker/Kubernetes)
- [ ] More Timeframes (30min, 15min, 5min, 1min)
- [ ] Options Analysis
- [ ] Portfolio Management

## 📚 Referenzen

- [scipy.signal.find_peaks](https://docs.scipy.org/doc/scipy/reference/generated/scipy.signal.find_peaks.html)
- [PostgreSQL Connection Pooling](https://www.psycopg.org/docs/pool.html)
- [Python Multiprocessing](https://docs.python.org/3/library/concurrent.futures.html)
- [Streamlit](https://docs.streamlit.io/)
- [yfinance](https://github.com/ranaroussi/yfinance)

---

**Built with ❤️ for Traders**
