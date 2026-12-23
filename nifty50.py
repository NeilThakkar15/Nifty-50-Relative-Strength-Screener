import time
from datetime import datetime, timedelta
from flask import Flask, jsonify, render_template_string, request
import yfinance as yf

app = Flask(__name__)

# All 50 Nifty 50 companies (NSE tickers with .NS suffix)
NIFTY_50 = {
    "ADANIENT.NS": "Adani Enterprises",
    "ADANIPORTS.NS": "Adani Ports & SEZ",
    "APOLLOHOSP.NS": "Apollo Hospitals",
    "ASIANPAINT.NS": "Asian Paints",
    "AXISBANK.NS": "Axis Bank",
    "BAJAJ-AUTO.NS": "Bajaj Auto",
    "BAJFINANCE.NS": "Bajaj Finance",
    "BAJAJFINSV.NS": "Bajaj Finserv",
    "BEL.NS": "Bharat Electronics",
    "BHARTIARTL.NS": "Bharti Airtel",
    "BSE.NS": "BSE Ltd",
    "CIPLA.NS": "Cipla",
    "COALINDIA.NS": "Coal India",
    "DRREDDY.NS": "Dr. Reddy's Labs",
    "EICHERMOT.NS": "Eicher Motors",
    "ETERNAL.NS": "Eternal (Zomato)",
    "GRASIM.NS": "Grasim Industries",
    "HCLTECH.NS": "HCL Technologies",
    "HDFCBANK.NS": "HDFC Bank",
    "HDFCLIFE.NS": "HDFC Life",
    "HINDALCO.NS": "Hindalco Industries",
    "HINDUNILVR.NS": "Hindustan Unilever",
    "ICICIBANK.NS": "ICICI Bank",
    "INFY.NS": "Infosys",
    "INDIGO.NS": "InterGlobe Aviation (IndiGo)",
    "ITC.NS": "ITC Ltd",
    "JIOFIN.NS": "Jio Financial Services",
    "JSWSTEEL.NS": "JSW Steel",
    "KOTAKBANK.NS": "Kotak Mahindra Bank",
    "LT.NS": "Larsen & Toubro",
    "M&M.NS": "Mahindra & Mahindra",
    "MARUTI.NS": "Maruti Suzuki",
    "MAXHEALTH.NS": "Max Healthcare",
    "NESTLEIND.NS": "Nestle India",
    "NTPC.NS": "NTPC Ltd",
    "ONGC.NS": "ONGC",
    "POWERGRID.NS": "Power Grid Corp",
    "RELIANCE.NS": "Reliance Industries",
    "SBILIFE.NS": "SBI Life Insurance",
    "SBIN.NS": "State Bank of India",
    "SHRIRAMFIN.NS": "Shriram Finance",
    "SUNPHARMA.NS": "Sun Pharma",
    "TCS.NS": "TCS",
    "TATACONSUM.NS": "Tata Consumer Products",
    "TMPV.NS": "Tata Motors Passenger Vehicles",
    "TATASTEEL.NS": "Tata Steel",
    "TECHM.NS": "Tech Mahindra",
    "TITAN.NS": "Titan Company",
    "TRENT.NS": "Trent Ltd",
    "ULTRACEMCO.NS": "UltraTech Cement",
}

# Consumer Brand -> Listed Parent Company mapping
BRAND_MAP = {
    "zudio": ("TRENT.NS", "Trent Ltd"),
    "westside": ("TRENT.NS", "Trent Ltd"),
    "star bazaar": ("TRENT.NS", "Trent Ltd"),
    "tanishq": ("TITAN.NS", "Titan Company"),
    "fastrack": ("TITAN.NS", "Titan Company"),
    "caratlane": ("TITAN.NS", "Titan Company"),
    "sonata": ("TITAN.NS", "Titan Company"),
    "zomato": ("ETERNAL.NS", "Eternal Ltd"),
    "blinkit": ("ETERNAL.NS", "Eternal Ltd"),
    "jio": ("RELIANCE.NS", "Reliance Industries"),
    "ajio": ("RELIANCE.NS", "Reliance Industries"),
    "reliance digital": ("RELIANCE.NS", "Reliance Industries"),
    "royal enfield": ("EICHERMOT.NS", "Eicher Motors"),
    "maggi": ("NESTLEIND.NS", "Nestle India"),
    "nescafe": ("NESTLEIND.NS", "Nestle India"),
    "kitkat": ("NESTLEIND.NS", "Nestle India"),
    "aashirvaad": ("ITC.NS", "ITC Ltd"),
    "sunfeast": ("ITC.NS", "ITC Ltd"),
    "classmate": ("ITC.NS", "ITC Ltd"),
    "bingo": ("ITC.NS", "ITC Ltd"),
    "dove": ("HINDUNILVR.NS", "Hindustan Unilever"),
    "surf excel": ("HINDUNILVR.NS", "Hindustan Unilever"),
    "lifebuoy": ("HINDUNILVR.NS", "Hindustan Unilever"),
    "lakme": ("HINDUNILVR.NS", "Hindustan Unilever"),
    "starbucks": ("TATACONSUM.NS", "Tata Consumer Products"),
    "tetley": ("TATACONSUM.NS", "Tata Consumer Products"),
    "tata salt": ("TATACONSUM.NS", "Tata Consumer Products"),
    "indigo": ("INDIGO.NS", "InterGlobe Aviation"),
    "airtel": ("BHARTIARTL.NS", "Bharti Airtel"),
    "nexon": ("TMPV.NS", "Tata Motors Passenger Vehicles"),
    "harrier": ("TMPV.NS", "Tata Motors Passenger Vehicles"),
    "punch": ("TMPV.NS", "Tata Motors Passenger Vehicles"),
    "thar": ("M&M.NS", "Mahindra & Mahindra"),
    "scorpio": ("M&M.NS", "Mahindra & Mahindra"),
    "xuv700": ("M&M.NS", "Mahindra & Mahindra"),
    "swift": ("MARUTI.NS", "Maruti Suzuki"),
    "baleno": ("MARUTI.NS", "Maruti Suzuki"),
    "pulsar": ("BAJAJ-AUTO.NS", "Bajaj Auto"),
}

# Cache results per (start_date, end_date) for 15 minutes
CACHE = {}
CACHE_TTL = 900


def parse_dates(start_str, end_str):
    """Validate and return (start_str, end_str, yf_end_str) or an error."""
    today = datetime.now().date()
    default_start = today - timedelta(days=365)

    try:
        start_dt = datetime.strptime(start_str, "%Y-%m-%d").date() if start_str else default_start
        end_dt = datetime.strptime(end_str, "%Y-%m-%d").date() if end_str else today
    except ValueError:
        return None, None, None, "Invalid date format. Please use the date picker."

    if start_dt >= end_dt:
        return None, None, None, "Start date must be earlier than End date."

    # yfinance's 'end' parameter is exclusive, so add 1 day to include the selected end date
    yf_end_str = (end_dt + timedelta(days=1)).strftime("%Y-%m-%d")
    return start_dt.strftime("%Y-%m-%d"), end_dt.strftime("%Y-%m-%d"), yf_end_str, None


def calc_return(series):
    """Calculate percentage return using actual closing prices on the first and last trading day."""
    clean = series.dropna()
    if len(clean) < 2:
        return None
    old_price = float(clean.iloc[0])
    new_price = float(clean.iloc[-1])
    if old_price == 0:
        return None
    pct = ((new_price - old_price) / old_price) * 100
    return {
        "old_price": round(old_price, 2),
        "new_price": round(new_price, 2),
        "old_date": clean.index[0].strftime("%d %b %Y"),
        "new_date": clean.index[-1].strftime("%d %b %Y"),
        "return_pct": round(pct, 2),
    }


def get_nifty50_rankings(start_str, end_str, yf_end_str):
    cache_key = (start_str, end_str)
    now = time.time()
    if cache_key in CACHE and (now - CACHE[cache_key]["timestamp"] < CACHE_TTL):
        return CACHE[cache_key]["data"]

    tickers = ["^NSEI"] + list(NIFTY_50.keys())
    # auto_adjust=False fetches the actual closing prices on those dates
    df = yf.download(tickers, start=start_str, end=yf_end_str, auto_adjust=False, progress=False)

    if df.empty or "Close" not in df:
        return {"error": "No market data found for this date range. Try a wider range."}

    close_df = df["Close"]
    if "^NSEI" not in close_df.columns:
        return {"error": "Could not fetch Nifty 50 benchmark data for these dates."}

    nifty_stats = calc_return(close_df["^NSEI"])
    if not nifty_stats:
        return {"error": "Not enough trading days in this date range to calculate returns."}

    nifty_ret = nifty_stats["return_pct"]
    stocks = []

    for ticker, name in NIFTY_50.items():
        if ticker not in close_df.columns:
            continue
        stats = calc_return(close_df[ticker])
        if not stats:
            continue
        rel_strength = round(stats["return_pct"] - nifty_ret, 2)
        stocks.append({
            "ticker": ticker.replace(".NS", ""),
            "company": name,
            "old_price": stats["old_price"],
            "new_price": stats["new_price"],
            "return_pct": stats["return_pct"],
            "relative_strength": rel_strength,
            "beats_nifty": rel_strength > 0,
        })

    # Decreasing order of relative strength vs Nifty 50
    stocks.sort(key=lambda x: x["relative_strength"], reverse=True)

    result = {
        "nifty50": nifty_stats,
        "stocks": stocks,
    }
    CACHE[cache_key] = {"timestamp": now, "data": result}
    return result


HTML_PAGE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Nifty 50 Relative Strength Screener</title>
  <style>
    * { box-sizing: border-box; font-family: system-ui, -apple-system, BlinkMacSystemFont, sans-serif; }
    body { margin: 0; background: #0f172a; color: #f8fafc; padding: 28px 20px; }
    .container { max-width: 1080px; margin: 0 auto; }
    h1 { margin: 0 0 6px; font-size: 1.85rem; }
    h2 { margin: 0; font-size: 1.25rem; }
    .subtitle { color: #94a3b8; margin: 0 0 22px; }

    .date-bar {
      display: flex; flex-wrap: wrap; align-items: flex-end; gap: 12px;
      background: #1e293b; border: 1px solid #334155; border-radius: 10px;
      padding: 16px; margin-bottom: 18px;
    }
    .date-field { display: flex; flex-direction: column; gap: 5px; }
    .date-field label { font-size: 0.78rem; color: #94a3b8; text-transform: uppercase; }
    input[type="date"], input[type="text"] {
      padding: 10px 14px; border-radius: 8px; border: 1px solid #334155;
      background: #0f172a; color: #fff; font-size: 0.95rem; outline: none;
    }
    input[type="date"] { color-scheme: dark; }
    input:focus { border-color: #3b82f6; }

    .presets { display: flex; gap: 6px; margin-left: auto; flex-wrap: wrap; }
    .preset-btn {
      background: #0f172a; border: 1px solid #334155; color: #cbd5e1;
      padding: 9px 12px; border-radius: 8px; cursor: pointer; font-size: 0.85rem; font-weight: 600;
    }
    .preset-btn:hover { border-color: #3b82f6; color: #fff; }

    .search-box { display: flex; gap: 10px; margin-bottom: 20px; }
    .search-box input { flex: 1; background: #1e293b; padding: 13px 16px; font-size: 1rem; }

    button.primary {
      padding: 11px 20px; border: none; border-radius: 8px; background: #3b82f6;
      color: #fff; font-weight: 600; cursor: pointer; font-size: 0.95rem;
    }
    button.primary:hover { background: #2563eb; }

    .card {
      background: #1e293b; border: 1px solid #334155; border-radius: 10px;
      padding: 18px; margin-bottom: 22px;
    }
    .grid {
      display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
      gap: 14px; margin-top: 12px;
    }
    .stat { background: #0f172a; padding: 12px 14px; border-radius: 8px; }
    .stat-label { font-size: 0.8rem; color: #94a3b8; }
    .stat-value { font-size: 1.25rem; font-weight: 700; margin-top: 4px; }

    .table-header {
      display: flex; justify-content: space-between; align-items: center;
      flex-wrap: wrap; gap: 12px; margin-bottom: 14px;
    }
    .filter-btns { display: flex; gap: 8px; }
    .filter-btn {
      background: #1e293b; border: 1px solid #334155; color: #cbd5e1;
      padding: 8px 14px; border-radius: 8px; cursor: pointer; font-size: 0.85rem; font-weight: 600;
    }
    .filter-btn.active { background: #3b82f6; border-color: #3b82f6; color: #fff; }

    .pos { color: #22c55e; }
    .neg { color: #ef4444; }
    .badge {
      display: inline-block; padding: 4px 10px; border-radius: 999px;
      font-size: 0.82rem; font-weight: 600;
    }
    .badge-pos { background: rgba(34, 197, 94, 0.15); color: #22c55e; }
    .badge-neg { background: rgba(239, 68, 68, 0.15); color: #ef4444; }

    .table-wrap { overflow-x: auto; border-radius: 10px; border: 1px solid #334155; }
    table { width: 100%; border-collapse: collapse; background: #1e293b; }
    th, td { padding: 12px 14px; text-align: left; border-bottom: 1px solid #334155; }
    th { background: #162032; color: #94a3b8; font-size: 0.8rem; text-transform: uppercase; }
    tr:last-child td { border-bottom: none; }
    tr:hover { background: #263349; }
    .hidden { display: none; }
    .loading { color: #94a3b8; padding: 20px 0; }
  </style>
</head>
<body>
  <div class="container">
    <h1>Nifty 50 Relative Strength Screener</h1>
    <p class="subtitle">Pick any custom date range to compare Nifty 50 stocks or search consumer brands (e.g., Zudio, Tanishq, Blinkit).</p>

    <!-- Custom Date Range Selector -->
    <div class="date-bar">
      <div class="date-field">
        <label for="startDate">Start Date</label>
        <input id="startDate" type="date" />
      </div>
      <div class="date-field">
        <label for="endDate">End Date</label>
        <input id="endDate" type="date" />
      </div>
      <button class="primary" onclick="applyDates()">Apply Dates</button>
      <div class="presets">
        <button class="preset-btn" onclick="setPreset(30)">1M</button>
        <button class="preset-btn" onclick="setPreset(90)">3M</button>
        <button class="preset-btn" onclick="setPreset(180)">6M</button>
        <button class="preset-btn" onclick="setPreset(365)">1Y</button>
      </div>
    </div>

    <!-- Brand / Stock Search -->
    <div class="search-box">
      <input id="searchInput" type="text" placeholder="Type a brand, company, or NSE symbol (e.g., Zudio, Maggi, TCS, DMART)..." />
      <button class="primary" onclick="searchBrand()">Check Stock</button>
    </div>

    <div id="searchResult" class="card hidden"></div>
    <div id="niftyBanner" class="card">Loading Nifty 50 benchmark data...</div>

    <div class="table-header">
      <h2>Nifty 50 Ranked by Relative Strength</h2>
      <div class="filter-btns">
        <button id="btnAll" class="filter-btn active" onclick="renderTable(false)">All 50 Stocks</button>
        <button id="btnBeat" class="filter-btn" onclick="renderTable(true)">Beating Nifty 50 Only</button>
      </div>
    </div>

    <div id="tableLoader" class="loading">Fetching data for all 50 stocks (takes ~5-10 seconds)...</div>
    <div id="tableWrap" class="table-wrap hidden">
      <table>
        <thead>
          <tr>
            <th>Rank</th>
            <th>NSE Code</th>
            <th>Company</th>
            <th id="thStartPrice">Closing Price (Start Date) (₹)</th>
            <th id="thEndPrice">Closing Price (End Date) (₹)</th>
            <th>Return</th>
            <th>vs Nifty 50 (RS)</th>
          </tr>
        </thead>
        <tbody id="tableBody"></tbody>
      </table>
    </div>
  </div>

  <script>
    let allStocks = [];
    let onlyBeatingMode = false;
    const fmtPct = (v) => `${v > 0 ? "+" : ""}${v.toFixed(2)}%`;

    function toISODate(d) {
      return d.toISOString().split("T")[0];
    }

    function setPreset(days) {
      const end = new Date();
      const start = new Date();
      start.setDate(end.getDate() - days);
      document.getElementById("startDate").value = toISODate(start);
      document.getElementById("endDate").value = toISODate(end);
      applyDates();
    }

    function getDateParams() {
      const start = document.getElementById("startDate").value;
      const end = document.getElementById("endDate").value;
      return `start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`;
    }

    function applyDates() {
      loadNifty50();
      if (document.getElementById("searchInput").value.trim()) {
        searchBrand();
      }
    }

    function renderTable(onlyBeating) {
      onlyBeatingMode = onlyBeating;
      document.getElementById("btnAll").classList.toggle("active", !onlyBeating);
      document.getElementById("btnBeat").classList.toggle("active", onlyBeating);

      const list = onlyBeating ? allStocks.filter(s => s.beats_nifty) : allStocks;
      const tbody = document.getElementById("tableBody");
      tbody.innerHTML = list.map((s, i) => `
        <tr>
          <td><strong>#${i + 1}</strong></td>
          <td><strong>${s.ticker}</strong></td>
          <td>${s.company}</td>
          <td>₹${s.old_price.toLocaleString("en-IN")}</td>
          <td>₹${s.new_price.toLocaleString("en-IN")}</td>
          <td class="${s.return_pct >= 0 ? "pos" : "neg"}">${fmtPct(s.return_pct)}</td>
          <td>
            <span class="badge ${s.beats_nifty ? "badge-pos" : "badge-neg"}">
              ${fmtPct(s.relative_strength)}
            </span>
          </td>
        </tr>
      `).join("");
    }

    async function loadNifty50() {
      document.getElementById("niftyBanner").innerHTML = "Loading Nifty 50 benchmark data for selected dates...";
      document.getElementById("tableLoader").classList.remove("hidden");
      document.getElementById("tableLoader").innerText = "Fetching data for all 50 stocks...";
      document.getElementById("tableWrap").classList.add("hidden");

      try {
        const res = await fetch(`/api/nifty50?${getDateParams()}`);
        const data = await res.json();

        if (data.error) {
          document.getElementById("niftyBanner").innerHTML = `<span class="neg">${data.error}</span>`;
          document.getElementById("tableLoader").innerText = "Could not load stocks for these dates.";
          return;
        }

        const n = data.nifty50;
        const beatingCount = data.stocks.filter(s => s.beats_nifty).length;

        // Update table price headings with the exact trading dates
        document.getElementById("thStartPrice").innerText = `Closing Price (${n.old_date}) (₹)`;
        document.getElementById("thEndPrice").innerText = `Closing Price (${n.new_date}) (₹)`;

        document.getElementById("niftyBanner").innerHTML = `
          <strong>Nifty 50 Benchmark (^NSEI)</strong> &nbsp;
          <span style="color:#94a3b8">(Actual Trading Dates: ${n.old_date} → ${n.new_date})</span>
          <div class="grid">
            <div class="stat"><div class="stat-label">Closing Price (${n.old_date})</div><div class="stat-value">${n.old_price.toLocaleString("en-IN")}</div></div>
            <div class="stat"><div class="stat-label">Closing Price (${n.new_date})</div><div class="stat-value">${n.new_price.toLocaleString("en-IN")}</div></div>
            <div class="stat"><div class="stat-label">Nifty 50 Return</div><div class="stat-value ${n.return_pct >= 0 ? "pos" : "neg"}">${fmtPct(n.return_pct)}</div></div>
            <div class="stat"><div class="stat-label">Stocks Beating Nifty</div><div class="stat-value">${beatingCount} / ${data.stocks.length}</div></div>
          </div>
        `;

        allStocks = data.stocks;
        renderTable(onlyBeatingMode);
        document.getElementById("tableLoader").classList.add("hidden");
        document.getElementById("tableWrap").classList.remove("hidden");
      } catch (err) {
        document.getElementById("niftyBanner").innerHTML = `<span class="neg">Error connecting to backend.</span>`;
      }
    }

    async function searchBrand() {
      const q = document.getElementById("searchInput").value.trim();
      const box = document.getElementById("searchResult");
      if (!q) return;

      box.classList.remove("hidden");
      box.innerHTML = "Searching NSE data for selected dates...";

      try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(q)}&${getDateParams()}`);
        const data = await res.json();

        if (data.error) {
          box.innerHTML = `<span class="neg">${data.error}</span>`;
          return;
        }

        const brandTag = data.brand_matched
          ? `<span style="color:#94a3b8">Brand "${data.brand_matched}" → </span>`
          : "";

        const verdict = data.beats_nifty
          ? `<span class="badge badge-pos">Outperforming Nifty 50</span>`
          : `<span class="badge badge-neg">Underperforming Nifty 50</span>`;

        box.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
            <div>${brandTag}<strong>${data.company} (${data.ticker})</strong></div>
            ${verdict}
          </div>
          <div class="grid">
            <div class="stat"><div class="stat-label">Closing Price (${data.stock.old_date})</div><div class="stat-value">₹${data.stock.old_price.toLocaleString("en-IN")}</div></div>
            <div class="stat"><div class="stat-label">Closing Price (${data.stock.new_date})</div><div class="stat-value">₹${data.stock.new_price.toLocaleString("en-IN")}</div></div>
            <div class="stat"><div class="stat-label">Stock Return</div><div class="stat-value ${data.stock.return_pct >= 0 ? "pos" : "neg"}">${fmtPct(data.stock.return_pct)}</div></div>
            <div class="stat"><div class="stat-label">vs Nifty 50 (${fmtPct(data.nifty50.return_pct)})</div><div class="stat-value ${data.beats_nifty ? "pos" : "neg"}">${fmtPct(data.relative_strength)}</div></div>
          </div>
        `;
      } catch (err) {
        box.innerHTML = `<span class="neg">Search failed. Please try again.</span>`;
      }
    }

    document.getElementById("searchInput").addEventListener("keypress", (e) => {
      if (e.key === "Enter") searchBrand();
    });

    // Initialize default dates to 1 Year ago -> Today
    setPreset(365);
  </script>
</body>
</html>
"""


@app.route("/")
def home():
    return render_template_string(HTML_PAGE)


@app.route("/api/nifty50")
def api_nifty50():
    start_str, end_str, yf_end_str, err = parse_dates(
        request.args.get("start"), request.args.get("end")
    )
    if err:
        return jsonify({"error": err}), 400
    return jsonify(get_nifty50_rankings(start_str, end_str, yf_end_str))


@app.route("/api/search")
def api_search():
    query = request.args.get("q", "").strip().lower()
    if not query:
        return jsonify({"error": "Please enter a brand, company name, or NSE code."}), 400

    start_str, end_str, yf_end_str, err = parse_dates(
        request.args.get("start"), request.args.get("end")
    )
    if err:
        return jsonify({"error": err}), 400

    ticker = None
    company_name = None
    matched_brand = None

    # 1. Check Brand Dictionary
    for brand, (sym, comp) in BRAND_MAP.items():
        if query in brand or brand in query:
            ticker, company_name, matched_brand = sym, comp, brand.title()
            break

    # 2. Check Nifty 50 companies/tickers
    if not ticker:
        for sym, comp in NIFTY_50.items():
            if query in comp.lower() or query == sym.replace(".NS", "").lower():
                ticker, company_name = sym, comp
                break

    # 3. Fallback: try direct NSE ticker (e.g., typing "DMART" -> "DMART.NS")
    if not ticker:
        clean_sym = query.upper().replace(".NS", "").replace(" ", "")
        ticker = f"{clean_sym}.NS"
        company_name = clean_sym

    # auto_adjust=False fetches the actual closing prices on those dates
    hist = yf.Ticker(ticker).history(start=start_str, end=yf_end_str, auto_adjust=False)
    if hist.empty or "Close" not in hist:
        return jsonify({"error": f"Could not find NSE stock data for '{query}' in this date range."}), 404

    stock_stats = calc_return(hist["Close"])
    if not stock_stats:
        return jsonify({"error": f"Not enough trading days for '{ticker}' in this date range."}), 404

    nifty_payload = get_nifty50_rankings(start_str, end_str, yf_end_str)
    if "error" in nifty_payload:
        return jsonify(nifty_payload), 500

    nifty_data = nifty_payload["nifty50"]
    rel_strength = round(stock_stats["return_pct"] - nifty_data["return_pct"], 2)

    return jsonify({
        "brand_matched": matched_brand,
        "ticker": ticker.replace(".NS", ""),
        "company": company_name,
        "stock": stock_stats,
        "nifty50": nifty_data,
        "relative_strength": rel_strength,
        "beats_nifty": rel_strength > 0,
    })


if __name__ == "__main__":
    print("Starting app at http://127.0.0.1:5001")
    app.run(debug=True, port=5001)