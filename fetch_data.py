"""tickers.json の銘柄の日足(2年分)を Yahoo Finance から取得し data/ に保存する。"""
import json, time, urllib.request, urllib.parse
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

def fname(s):
    return s.replace("^", "_").replace("=", "_")


def fetch(symbol):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(symbol) + "?range=2y&interval=1d")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        res = json.load(r)["chart"]["result"][0]
    q = res["indicators"]["quote"][0]
    candles = []
    for i, ts in enumerate(res["timestamp"]):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if None in (o, h, l, c):
            continue
        candles.append({
            "time": datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d"),
            "open": round(o, 4), "high": round(h, 4),
            "low": round(l, 4), "close": round(c, 4),
            "volume": q["volume"][i] or 0,
        })
    return {"currency": res["meta"].get("currency", ""), "candles": candles}

tickers = json.loads((ROOT / "tickers.json").read_text(encoding="utf-8"))
ok = []
for t in tickers:
    try:
        d = fetch(t["symbol"])
        d.update(symbol=t["symbol"], name=t["name"])
        (DATA / (fname(t["symbol"]) + ".json")).write_text(
            json.dumps(d, ensure_ascii=False), encoding="utf-8")
        ok.append({"symbol": t["symbol"], "name": t["name"], "group": t.get("group", ""),
                   "file": fname(t["symbol"]) + ".json"})
        print("OK  ", t["symbol"], len(d["candles"]))
    except Exception as e:
        print("FAIL", t["symbol"], e)
    time.sleep(1)

(DATA / "index.json").write_text(json.dumps({
    "updated": datetime.now(timezone.utc).isoformat(timespec="minutes"),
    "tickers": ok}, ensure_ascii=False), encoding="utf-8")
