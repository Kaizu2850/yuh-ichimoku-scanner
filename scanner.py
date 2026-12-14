import yfinance as yf
import pandas as pd
from pathlib import Path

TICKERS = """
MMM ACN ADBE AFRM ABNB GOOG MO AMZN AMD AS
AAL AXP AMGN AAPL AMAT ARM T BAC BRK-B BYND
BNTX BIRK BLK BA BKNG AVGO BMBL AI CCL CAT
CHKP CVX CB CSCO C NET KO COIN CL CMCSA COST
CRWD DDOG DELL DAL DPZ EBAY EA LLY ENPH EL
ETSY EXPE XOM FDX FSLR F FTNT GRMN GE GIS
GM GS GT GPRO HOG HAS HD HON HPQ IBM INTC
INTU IRBT DE JNJ JPM KHC KMB LIN LMT LOW
LCID LULU LYFT MSGE MANU MAR MA MTCH MCD MRK
META MU MSFT MSTR MRNA MDLZ MNST MCO MS NFLX
NKE NCLH NVAX NVDA ONON ORCL PG PLTR PANW
PYPL PTON PEP PFE PM PINS PLUG QCOM O RDDT
RIVN RBLX ROKU SPGI CRM NOW SNAP SNOW SPOT
SBUX SMCI TTWO TGT TSLA TXN TKO UBER UAA UPS
VZ V WMT DIS WBD YUM ZM ZS
ABBN.SW ACLN.SW ADEN.SW ALC.SW AMS.SW
ARYN.SW AVOL.SW BALN.SW BCGE.SW BCVN.SW
BSLN.SW BSKP.SW BION.SW BELL.SW BEKN.SW
BKW.SW BOSN.SW CALN.SW CMBN.SW CLN.SW
DOCM.SW DOKA.SW EMMN.SW EMSN.SW FHZN.SW
GALD.SW GEBN.SW GIVN.SW HOLN.SW IDIA.SW
IMPN.SW BAER.SW JFN.SW KUD.SW KNIN.SW
LISN.SW LOGN.SW LONN.SW LUKN.SW MOZN.SW
NESN.SW NOVN.SW PGHN.SW PSPN.SW CFR.SW
ROG.SW SDZ.SW SCHN.SW SGSN.SW SIKA.SW
SOON.SW SGKN.SW SRAIL.SW STMN.SW SUN.SW
SUNN.SW UHR.SW SLHN.SW SPSN.SW SREN.SW
SCMN.SW SQN.SW TEMN.SW UBSG.SW VATN.SW
VACN.SW VONN.SW ZURN.SW
ABI.BR AC.PA AF.PA AI.PA AIR.PA ALO.PA
CS.PA BNP.PA CDI.PA ACA.PA BN.PA ENGI.PA
RMS.PA KER.PA OR.PA MC.PA ML.PA ORA.PA
RNO.PA SAN.PA GLE.PA TTE.PA UBI.PA VIE.PA
VIV.PA ADS.DE ALV.DE BAS.DE BAYN.DE BMW.DE
BVB.DE CBK.DE DBK.DE DTE.DE EOAN.DE HFG.DE
BOSS.DE IFX.DE LHA.DE MUV2.DE PAH3.DE PUM.DE
RWE.DE SAP.DE SIE.DE ENR.DE SIX2.DE TMV.DE
TKA.DE TUI1.DE VOW.DE ZAL.DE
CSBGC3.SW CSBGC7.SW CSBGC0.SW CHCORP.SW
""".split()
CRYPTOS = """
BTC ETH SOL XRP ADA AVAX LINK DOT DOGE LTC
BCH HBAR NEAR ICP ATOM ALGO AAVE UNI RENDER
FIL ETC XTZ XLM ONDO IMX POL MKR COMP LDO
ENS GRT GALA AXS SAND MANA APE AUDIO CHZ
ENJ EOS ZRX BNT SHIB PEPE BONK WIF FLOKI
TRUMP MELANIA
""".split()

TICKERS += [coin + "-USD" for coin in CRYPTOS]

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
