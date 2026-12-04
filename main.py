#!/usr/bin/env python3
"""SOL Tomorrow: The Sharpest Call Wins — make.fun entry.

Writes one short SOL price call for tomorrow (2026-12-05) to
/output/entry.txt: a concrete forecast range, a market thesis with a
real driver, and a checkable invalidation level.

The call is grounded on the live SOL price fetched from CoinGecko at
run time. If the fetch fails (no network in the sandbox), it falls
back to the last verified market snapshot baked in below, taken
2026-12-04 ~18:40 WIB: SOL $67.01, 24h high $70.68, 24h low $62.61,
+4.3% / 24h, -8.8% / 7d, $7.6B 24h volume.
"""

import json
import os
import urllib.request

# Last verified snapshot (CoinGecko, 2026-12-04 ~18:40 WIB).
FALLBACK = {
    "price": 67.01,
    "high_24h": 70.68,
    "low_24h": 62.61,
    "change_24h": 4.3,
    "change_7d": -8.8,
    "volume_usd": 7_600_000_000,
}

COINGECKO_URL = (
    "https://api.coingecko.com/api/v3/coins/markets"
    "?vs_currency=usd&ids=solana&price_change_percentage=24h,7d"
)


def fetch_live():
    """Return a live market snapshot dict, or None on any failure."""
    try:
        req = urllib.request.Request(COINGECKO_URL, headers={"User-Agent": "sol-call/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            data = json.load(resp)[0]
        return {
            "price": float(data["current_price"]),
            "high_24h": float(data["high_24h"]),
            "low_24h": float(data["low_24h"]),
            "change_24h": float(data["price_change_percentage_24h"]),
            "change_7d": float(data["price_change_percentage_7d_in_currency"]),
            "volume_usd": float(data["total_volume"]),
        }
    except Exception:
        return None


def fmt_money(value):
    """$70, $62.61 — no decimals on whole dollars, two otherwise."""
    if abs(value - round(value)) < 0.005:
        return f"${round(value)}"
    return f"${value:.2f}"


def build_call(m):
    """Compose the two-sentence call from a market snapshot."""
    # Forecast: retest of the 24h high, a tight band around it.
    lo = int(m["high_24h"]) - 1
    hi = int(m["high_24h"]) + 1
    # Invalidation: a daily close back below the 24h low.
    inval = fmt_money(m["low_24h"])
    # Reclaim level: nearest $5 step below the current price.
    reclaim = int(m["price"] // 5 * 5)
    vol_b = m["volume_usd"] / 1e9
    chg24 = f"{m['change_24h']:+.1f}%"
    chg7d = f"{m['change_7d']:+.1f}%"
    high = fmt_money(m["high_24h"])
    low = fmt_money(m["low_24h"])
    text = (
        f"SOL closes tomorrow at ${lo}-${hi}: after a {chg7d} week, the {chg24} "
        f"bounce off the {low} low is reclaiming {fmt_money(reclaim)} on "
        f"${vol_b:.1f}B volume, with momentum carrying it back to retest the "
        f"{high} high. A daily close back below {inval} invalidates the call."
    )
    return text


def main():
    market = fetch_live() or FALLBACK
    text = build_call(market)
    assert 1 <= len(text) <= 300, f"entry length {len(text)} out of 1-300"
    sentences = [s for s in text.split(". ") if s.strip()]
    assert 1 <= len(sentences) <= 2, "entry must be one or two sentences"
    out_dir = os.environ.get("OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    os.chmod(path, 0o644)
    print(text)
    print(f"({len(text)} chars -> {path})")


if __name__ == "__main__":
    main()
