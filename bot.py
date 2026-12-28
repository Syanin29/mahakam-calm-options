"""Mahakam Calm Options: small long-premium defined-risk option slices.

Gamma-10 (MPPM) punishes variance, so the bot only ever BUYS options
(max loss = premium paid, no naked shorts, no margin spiral): one contract
each on a few liquid underlyings, expiry at least 10 days out, strike near
the middle of the listed chain (near-the-money), calls and puts balanced.
Positions are topped up only when flat, never averaged into losers.
Daily brake at -1.0%, profit lock at +2.0%, flatten before the deadline.
Paper only on predicted.gg; orders tagged mf1.<commit8>.<n>.
"""
import json, os, time, urllib.request, urllib.error, datetime, subprocess
API = os.environ.get("PREDICTED_API_URL", "https://api.predicted.gg")
KEY = os.environ["CT_API_KEY"]
COMMIT8 = os.environ.get("RACE_COMMIT8", "dev00000")
SEQ = int(os.environ.get("SEQ_START", "1"))
UNDERLYINGS = ["SPY", "QQQ", "IWM", "DIA"]
CLOSE_TS = 1799098200  # 2027-01-04T21:30Z deadline; flatten 3h before

def call(method, path, body=None):
    req = urllib.request.Request(API + path,
        data=json.dumps(body).encode() if body else None, method=method,
        headers={"Authorization": "Bearer " + KEY, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def positions():
    d = call("GET", "/v1/positions")
    return d.get("items") or d.get("positions") or []

def equity():
    d = call("GET", "/v1/account")
    return float(d.get("equity") or d.get("cash") or 100000)

def place(symbol, side, qty):
    global SEQ
    body = {"client_order_id": f"mf1.{COMMIT8}.{SEQ}", "symbol": symbol,
            "asset_class": "option", "side": side, "type": "market",
            "time_in_force": "day", "qty": str(qty)}
    SEQ += 1
    try:
        d = call("POST", "/v1/orders", body); o = d.get("order", d)
        print("order", symbol, side, qty, o.get("status"),
              o.get("filled_qty"), o.get("id"), flush=True)
        return o
    except urllib.error.HTTPError as e:
        print("order refused", symbol, e.code, e.read()[:300], flush=True)
        return None

def flatten():
    for p in positions():
        qty = float(p.get("qty", 0))
        if qty == 0:
            continue
        place(p["symbol"], "sell" if qty > 0 else "buy", abs(qty))
        time.sleep(20)

def chain(underlying):
    """Listed contracts near the trading window (curl: large pages truncate
    under urllib through the egress proxy). Symbol order = expiry order, so
    stop once a whole page expires beyond the window."""
    items, cursor = [], None
    horizon = datetime.date.today() + datetime.timedelta(days=50)
    for _ in range(30):
        q = f"/v1/instruments?asset_class=option&underlying={underlying}&limit=500"
        if cursor:
            q += f"&cursor={cursor}"
        out = subprocess.check_output(
            ["curl", "-sS", "--max-time", "30", "-H", "Authorization: Bearer " + KEY,
             API + q], timeout=60)
        d = json.loads(out)
        batch = d.get("items") or []
        items += batch
        cursor = d.get("next_cursor")
        if batch and min(i["expiration"] for i in batch) > horizon.isoformat():
            break
        if not d.get("has_more") or not cursor:
            break
    return items

def pick(underlying, option_type):
    today = datetime.date.today()
    cands = []
    for it in chain(underlying):
        if it.get("option_type") != option_type:
            continue
        exp = datetime.date.fromisoformat(it["expiration"])
        if (exp - today).days < 10 or (exp - today).days > 45:
            continue
        cands.append(it)
    if not cands:
        return None
    # nearest expiry bucket, then middle strike of that bucket (near-the-money)
    exps = sorted({c["expiration"] for c in cands})
    bucket = [c for c in cands if c["expiration"] == exps[0]]
    bucket.sort(key=lambda c: float(c["strike"]))
    return bucket[len(bucket) // 2]["symbol"]

def rebalance(eq):
    held = {p["symbol"] for p in positions() if float(p.get("qty", 0)) != 0}
    print("held", held, flush=True)
    if len(held) >= 6:
        return
    plan = [("SPY", "call"), ("SPY", "put"), ("QQQ", "call"),
            ("QQQ", "put"), ("IWM", "call"), ("DIA", "put")]
    for underlying, otype in plan:
        if len(held) >= 6:
            break
        try:
            sym = pick(underlying, otype)
        except Exception as e:
            print("pick err", underlying, otype, repr(e), flush=True); continue
        if not sym or sym in held:
            continue
        if place(sym, "buy", 1):
            held.add(sym)
        time.sleep(65)

def main():
    start_eq = equity(); day_start = start_eq; day = time.gmtime().tm_yday
    print("start equity", start_eq, flush=True)
    while True:
        try:
            eq = equity(); print("equity", eq, flush=True)
            if time.time() > CLOSE_TS - 3 * 3600:
                flatten(); print("flattened before close", flush=True); return
            if time.gmtime().tm_yday != day:
                day = time.gmtime().tm_yday; day_start = eq
            if eq < start_eq * 0.985 or eq > start_eq * 1.02:
                flatten(); print("lock/brake flatten", eq, flush=True); time.sleep(21600); continue
            if eq < day_start * 0.99:
                print("daily brake", flush=True); time.sleep(3600); continue
            rebalance(eq)
            time.sleep(21600)
        except Exception as e:
            print("loop err", repr(e), flush=True); time.sleep(300)

if __name__ == "__main__":
    main()
