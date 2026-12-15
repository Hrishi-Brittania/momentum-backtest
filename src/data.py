"""Download, store and load raw price data.

Run once:   python -m src.data
The CSV written to data/raw/ is the raw record. Never edit it by hand; if you
re-download, the SHA-256 in the metadata file will change and the results with it.
"""
import hashlib
import json
from datetime import datetime, timezone

import pandas as pd

from . import config as C


def sha256_of(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download_prices() -> pd.DataFrame:
    """Fetch dividend- and split-adjusted daily closes from Yahoo Finance."""
    import yfinance as yf  # imported here so the rest of the repo runs without it

    raw = yf.download(C.TICKERS, start=C.START, end=C.END_EXCLUSIVE,
                      auto_adjust=True, progress=False)
    prices = raw["Close"][C.TICKERS]
    prices.index.name = "date"
    return prices


def save_prices(prices: pd.DataFrame) -> None:
    C.DATA_RAW.mkdir(parents=True, exist_ok=True)
    prices.to_csv(C.PRICES_CSV)
    meta = {
        "downloaded_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "Yahoo Finance via yfinance (auto_adjust=True, 'Close')",
        "tickers": C.TICKERS,
        "start": str(prices.index.min().date()),
        "end": str(prices.index.max().date()),
        "rows": int(len(prices)),
        "sha256": sha256_of(C.PRICES_CSV),
    }
    C.META_JSON.write_text(json.dumps(meta, indent=2))
    print(f"Saved {len(prices)} rows to {C.PRICES_CSV}")


def validate_prices(prices: pd.DataFrame) -> list[str]:
    """Sanity-check the data. Returns warnings; raises on fatal problems.

    We *flag* oddities (e.g. huge one-day moves) but never silently 'fix' them.
    """
    warnings = []
    if not prices.index.is_monotonic_increasing or prices.index.has_duplicates:
        raise ValueError("Price index must be sorted with no duplicate dates")
    if (prices.dropna(how="all") <= 0).any().any():
        raise ValueError("Non-positive prices found")
    empty = [c for c in prices if prices[c].notna().sum() == 0]
    if empty:
        raise ValueError(f"No data at all for: {empty}")
    for col in prices:
        first = prices[col].first_valid_index()
        if first > pd.Timestamp("2006-06-30"):
            warnings.append(f"{col}: first price on {first.date()} (late start)")
    big = (prices.pct_change(fill_method=None).abs() > 0.30).sum()
    for col, n in big[big > 0].items():
        warnings.append(f"{col}: {n} daily moves above 30% (check for data errors)")
    return warnings


def load_prices() -> pd.DataFrame:
    if not C.PRICES_CSV.exists():
        raise FileNotFoundError(
            f"{C.PRICES_CSV} not found. Run `python -m src.data` first.")
    prices = pd.read_csv(C.PRICES_CSV, index_col=0, parse_dates=True).sort_index()
    prices = prices.dropna(how="all")
    return prices


if __name__ == "__main__":
    px = download_prices()
    save_prices(px)
    for w in validate_prices(px):
        print("WARNING:", w)
