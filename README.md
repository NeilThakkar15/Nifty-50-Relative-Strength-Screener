# Nifty 50 Relative Strength Screener

A full-stack web application for Indian stock market investors to identify outperforming Nifty 50 stocks using **Relative Strength (RS)** against the Nifty 50 benchmark (`^NSEI`). Includes a consumer **Brand-to-Company Search Engine** and custom date-range analysis.

---

## Key Features

- **Nifty 50 Relative Strength Rankings:** Automatically fetches historical NSE closing prices for all 50 Nifty 50 constituents and ranks them in decreasing order of excess return over the Nifty 50 index.
- **Custom Date Range & Presets:** Analyze performance across any custom Start Date and End Date, or use quick **1M / 3M / 6M / 1Y** presets. Automatically snaps to the nearest valid NSE trading days if a weekend or market holiday is selected.
- **Brand-to-Company Search Engine:** Search everyday consumer brands (e.g., *Zudio*, *Tanishq*, *Blinkit*, *Royal Enfield*, *Maggi*) to automatically resolve their listed parent company on the NSE and compare its return against Nifty 50. Also supports direct NSE symbol lookups (e.g., `DMART`, `TCS`).
- **Outperformer Filter:** Toggle between **All 50 Stocks** and **Beating Nifty 50 Only** with a single click.
- **Fast Caching:** Uses a 15-minute in-memory cache per date range to minimize API calls and keep the dashboard responsive.

---

## How Relative Strength is Calculated

For any selected date range (using actual NSE closing prices):

1. **Percentage Return:**
   $$\text{Return (\%)} = \frac{\text{Closing Price}_{\text{end}} - \text{Closing Price}_{\text{start}}}{\text{Closing Price}_{\text{start}}} \times 100$$

2. **Relative Strength (Excess Return):**
   $$\text{Relative Strength (\%)} = \text{Stock Return (\%)} - \text{Nifty 50 Return (\%)}$$

- A **positive RS** indicates the stock outperformed the Nifty 50 during that period.
- A **negative RS** indicates the stock underperformed the benchmark.

---

## Tech Stack

- **Backend:** Python, Flask, Gunicorn
- **Market Data & Processing:** `yfinance`, Pandas
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (served via a clean single-file Flask architecture)

---

## Project Structure

```text
nifty50-screener/
├── nifty50.py          # Complete Flask backend, yfinance data engine, and frontend UI
├── requirements.txt    # Python dependencies
└── README.md           # Project documentation
