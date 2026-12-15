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
    for col in prices:
        first, last = prices[col].first_valid_index(), prices[col].last_valid_index()
        inner = prices.loc[first:last, col]
        n_gap = int(inner.isna().sum())
        if n_gap:
            warnings.append(f"{col}: {n_gap} missing cells inside its own history (gaps)")
        if last < prices.index[-1]:
            warnings.append(f"{col}: last price on {last.date()} (ends early)")
    idx_gap = prices.index.to_series().diff().dt.days
    for d, n in idx_gap[idx_gap > 5].items():
        warnings.append(f"calendar gap of {int(n)} days ending {d.date()} (all assets)")
    big = (prices.pct_change(fill_method=None).abs() > 0.30).sum()
    for col, n in big[big > 0].items():
        warnings.append(f"{col}: {n} daily moves above 30% (check for data errors)")
    return warnings


def read_price_file(path) -> pd.DataFrame:
    """Read a wide price file: a 'Date' column then one column per ticker.

    Tolerant of tab- or comma-separated files (sep is sniffed), of a capital-D
    'Date' header, of a UTF-8 BOM and of CRLF line endings. Blank cells stay NaN;
    nothing is filled or edited.
    """
    df = pd.read_csv(path, sep=None, engine="python", encoding="utf-8-sig")
    date_cols = [c for c in df.columns if str(c).strip().lower() == "date"]
    if len(date_cols) != 1:
        raise ValueError(f"Expected exactly one 'Date' column, got columns {list(df.columns)[:5]}...")
    df = df.set_index(date_cols[0])
    df.index = pd.to_datetime(df.index)
    df.index.name = "date"
    df.columns = [str(c).strip() for c in df.columns]
    return df.astype(float).sort_index()


def load_prices() -> pd.DataFrame:
    if not C.PRICES_CSV.exists():
        raise FileNotFoundError(
            f"{C.PRICES_CSV} not found. Copy the supplied CSV there, or run "
            "`python -m src.data --download`.")
    prices = read_price_file(C.PRICES_CSV)
    missing = [t for t in C.TICKERS if t not in prices.columns]
    extra = [c for c in prices.columns if c not in C.TICKERS]
    if missing or extra:
        raise ValueError(f"Ticker mismatch with config. missing={missing} extra={extra}")
    prices = prices[C.TICKERS].dropna(how="all")
    return prices


def register_supplied_csv() -> dict:
    """Write the metadata JSON (SHA-256, date range) for a user-supplied CSV.

    The CSV itself is never rewritten.
    """
    prices = read_price_file(C.PRICES_CSV)
    meta = {
        "registered_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source": "User-supplied file (adjusted closes), copied unedited",
        "tickers": list(prices.columns),
        "start": str(prices.index.min().date()),
        "end": str(prices.index.max().date()),
        "rows": int(len(prices)),
        "first_valid_date": {c: str(prices[c].first_valid_index().date()) for c in prices},
        "sha256": sha256_of(C.PRICES_CSV),
    }
    C.META_JSON.write_text(json.dumps(meta, indent=2))
    return meta


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true",
                    help="download from Yahoo Finance instead of using the supplied CSV")
    a = ap.parse_args()
    if a.download:
        px = download_prices()
        save_prices(px)
    else:
        meta = register_supplied_csv()
        print(f"Registered {C.PRICES_CSV.name}: {meta['rows']} rows, "
              f"{meta['start']} to {meta['end']}, sha256 {meta['sha256']}")
        px = load_prices()
    for w in validate_prices(px):
        print("WARNING:", w)
