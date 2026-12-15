"""Central configuration.

Every number that defines the strategy or the evaluation lives here, so that
(a) nothing is quietly tweaked inside analysis code, and
(b) the 'pre-registered' choices in HYPOTHESIS.md can be checked against code.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
PRICES_CSV = DATA_RAW / "etf_adj_close.csv"
META_JSON = DATA_RAW / "etf_adj_close.meta.json"
OUT = ROOT / "outputs"

# --- Universe: 20 liquid ETFs (some launched after 2006-01; see README) ------
# Universe changed (from TIP/AGG/UUP/FXE/XLU to DBA/SHY/USO/XLF/XLK) to match the
# supplied price file BEFORE any real-data result was computed.
ASSET_CLASS = {
    # equities (incl. REIT and sectors)
    "SPY": "equity", "QQQ": "equity", "IWM": "equity", "EFA": "equity",
    "EEM": "equity", "VNQ": "equity", "XLE": "equity", "XLF": "equity",
    "XLK": "equity", "XLV": "equity",
    # bonds
    "TLT": "bond", "IEF": "bond", "SHY": "bond", "LQD": "bond", "HYG": "bond",
    # commodities
    "DBA": "commodity", "DBC": "commodity", "GLD": "commodity",
    "SLV": "commodity", "USO": "commodity",
}
TICKERS = list(ASSET_CLASS)

# yfinance's `end` is exclusive, so this gives data through 2025-12-31.
START = "2006-01-01"
END_EXCLUSIVE = "2026-01-01"

# --- Train / test split ------------------------------------------------------
# Development period contains 2008. Held-out period contains 2020 and 2022.
TRAIN_END = "2016-12-31"
TEST_START = "2017-01-01"

# --- Strategy (fixed in advance, from the literature; see HYPOTHESIS.md) -----
LOOKBACK = 252        # trading days (~12 months)
SKIP = 21             # most recent ~1 month is skipped
VOL_SPAN = 60         # EWMA span for ex-ante volatility estimate
TARGET_VOL = 0.10     # per-asset annualised vol target before averaging
MAX_LEVERAGE = 3.0    # cap on per-asset vol-scaling multiplier
COST_BPS = 5.0        # one-way cost per unit of turnover (commission + spread)

# --- Evaluation --------------------------------------------------------------
SEED = 20260101
N_PERM = 1000          # circular-shift null draws
N_BOOT = 2000          # block-bootstrap draws
BOOT_BLOCK = 20        # trading days per bootstrap block
N_SUBSETS = 200        # random sub-universe draws
SUBSET_SIZE = 15

GRID_LOOKBACKS = [63, 126, 189, 252, 378]
GRID_SKIPS = [0, 21]
COST_GRID_BPS = [0, 2, 5, 10, 20]

# --- Pre-registered decision criteria (mirrors HYPOTHESIS.md) ----------------
CRIT_ALPHA = 0.05           # significance level
CRIT_COST_BPS = 10.0        # signal must stay profitable at this cost
CRIT_SUBSET_FRAC = 0.70     # share of random sub-universes with positive test Sharpe
CRIT_GRID_FRAC = 0.70       # share of grid cells with positive test Sharpe
