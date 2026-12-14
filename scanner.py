import yfinance as yf
import pandas as pd
from pathlib import Path

TICKERS = [
    "AAPL", "TSLA", "NESN.SW", "MC.PA",
    "COIN", "KO", "COST", "NET", "CRWD", "BA"
]

now = pd.Timestamp.now(tz="UTC").tz_localize(None)
week = now.normalize() - pd.Timedelta(days=now.weekday())
target = week - pd.Timedelta(days=1)

results = []

for ticker in TICKERS:
    try:
        d = yf.Ticker(ticker).history(
            period="3y",
            interval="1d",
            auto_adjust=False
        )

        if d.empty:
            raise ValueError("Donnees indisponibles")

        d.index = d.index.tz_localize(None)
        d = d[d.index < week]

        w = d.resample("W-SUN").agg({
            "High": "max",
            "Low": "min",
            "Close": "last"
        }).dropna()

        if len(w) < 78 or w.index[-1] != target:
            raise ValueError("Historique incomplet")

        def mid(n):
            return (
                w.High.rolling(n).max()
                + w.Low.rolling(n).min()
            ) / 2

        span_a = ((mid(9) + mid(26)) / 2).shift(25)
        span_b = mid(52).shift(25)

        kumo = pd.concat(
            [span_a, span_b], axis=1
        ).max(axis=1, skipna=False)

        if pd.isna(kumo.iloc[-2]) or pd.isna(kumo.iloc[-1]):
            raise ValueError("Kumo indisponible")

        close = float(w.Close.iloc[-1])
        top = float(kumo.iloc[-1])

        signal = (
            close > top
            and w.Close.iloc[-2] <= kumo.iloc[-2]
        )

        results.append({
            "ticker": ticker,
            "week": str(target.date()),
            "close": round(close, 4),
            "kumo": round(top, 4),
            "distance_pct": round((close / top - 1) * 100, 2),
            "signal": "BREAKOUT" if signal else "NON",
            "error": ""
        })

    except Exception as e:
        results.append({
            "ticker": ticker,
            "week": str(target.date()),
            "signal": "ERREUR",
            "error": str(e)
        })

df = pd.DataFrame(results)

Path("reports").mkdir(exist_ok=True)
df.to_csv("reports/latest.csv", index=False)

signals = df[df.signal == "BREAKOUT"]
errors = df[df.signal == "ERREUR"]

report = [
    "# Scan Ichimoku Weekly - TEST",
    f"Semaine : {target.date()}",
    f"Actifs testes : {len(df)}",
    f"Actifs analyses : {len(df) - len(errors)}",
    f"Breakouts : {len(signals)}",
    f"Erreurs : {len(errors)}",
    "",
    "## Signaux"
]

for _, r in signals.iterrows():
    report.append(
        f"- {r.ticker} : cloture {r.close}, "
        f"Kumo {r.kumo}, distance {r.distance_pct}%"
    )

report.append("\n## Erreurs")

for _, r in errors.iterrows():
    report.append(f"- {r.ticker} : {r.error}")

Path("reports/latest.md").write_text(
    "\n".join(report), encoding="utf-8"
)

print("\n".join(report))
