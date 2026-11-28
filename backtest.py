import requests, time, csv, os

SYMBOL, INTERVAL = "BTCUSDT", "1h"
CACHE = "btc_1h.csv"
N_BATCHES = 6  # 6 x 1000 h ≈ 250 jours

BASE = dict(
    capital=1000.0,
    risk=0.01,        # risque 1 % du capital par trade
    sl_atr=1.5,       # stop = 1.5 x ATR
    rr=2.0,           # take profit = 2 x le risque
    rsi_lo=30, rsi_hi=45,   # zone RSI du LONG ; le SHORT utilise la zone miroir (100-hi, 100-lo)
    max_hold=72,      # sortie forcée après 72 h
    fee=0.0005,       # 0.05 % par côté (futures Binance ~0.04-0.05 %)
    slip=0.0002,      # slippage 0.02 %
    funding=0.0001,   # funding ~0.01 % par 8 h (coût moyen supposé, appliqué aux deux sens)
    allow_long=True,
    allow_short=True,
)

# ---------------------------------------------------------------- DONNÉES
def fetch():
    if os.path.exists(CACHE):
        with open(CACHE) as f:
            rows = [list(map(float, r)) for r in csv.reader(f)]
        print(f"📂 Cache chargé: {len(rows)} bougies")
        return rows
    print("📥 Téléchargement...")
    rows, end = [], int(time.time() * 1000)
    for _ in range(N_BATCHES):
        url = (f"https://api.binance.us/api/v3/klines?symbol={SYMBOL}"
               f"&interval={INTERVAL}&limit=1000&endTime={end}")
        for attempt in range(3):
            try:
                r = requests.get(url, timeout=15)
                r.raise_for_status()
                data = r.json()
                if isinstance(data, list) and data:
                    break
            except Exception as e:
                print("⚠️ retry", e); time.sleep(2)
        else:
            raise SystemExit("❌ Échec de téléchargement")
        rows = [[float(x) for x in c[:6]] for c in data] + rows
        end = int(data[0][0]) - 1
        time.sleep(0.5)
    rows = sorted({r[0]: r for r in rows}.values())
    with open(CACHE, "w", newline="") as f:
        csv.writer(f).writerows(rows)
    print(f"✅ {len(rows)} bougies")
    return rows

# ------------------------------------------------------------- INDICATEURS
def ema(v, n):
    k = 2 / (n + 1); out = [v[0]]
    for x in v[1:]:
        out.append(x * k + out[-1] * (1 - k))
    return out

def rsi_wilder(c, n=14):
    out = [50.0] * len(c)
    g = l = 0.0
    for i in range(1, n + 1):
        d = c[i] - c[i - 1]; g += max(d, 0); l += max(-d, 0)
    g /= n; l /= n
    out[n] = 100 if l == 0 else 100 - 100 / (1 + g / l)
    for i in range(n + 1, len(c)):
        d = c[i] - c[i - 1]
        g = (g * (n - 1) + max(d, 0)) / n
        l = (l * (n - 1) + max(-d, 0)) / n
        out[i] = 100 if l == 0 else 100 - 100 / (1 + g / l)
    return out

def atr_wilder(h, l, c, n=14):
    tr = [h[0] - l[0]] + [max(h[i] - l[i], abs(h[i] - c[i - 1]), abs(l[i] - c[i - 1]))
                          for i in range(1, len(c))]
    out = [tr[0]] * len(c)
    a = sum(tr[:n]) / n
    for i in range(n, len(c)):
        if i > n:
            a = (a * (n - 1) + tr[i]) / n
        out[i] = a
    return out

# ----------------------------------------------------------------- SIGNAUX
def signal(I, D, i, p):
    """+1 = LONG, -1 = SHORT, 0 = rien. Les deux sont mutuellement exclusifs."""
    c, e50, e200, r = D["c"][i], I["e50"][i], I["e200"][i], I["rsi"][i]
    if (p["allow_long"] and c > e50 > e200 and e50 > I["e50"][i - 10]
            and p["rsi_lo"] <= r <= p["rsi_hi"] and r > I["rsi"][i - 1]):
        return 1
    if (p["allow_short"] and c < e50 < e200 and e50 < I["e50"][i - 10]
            and 100 - p["rsi_hi"] <= r <= 100 - p["rsi_lo"] and r < I["rsi"][i - 1]):
        return -1
    return 0

# --------------------------------------------------------------- BACKTEST
def backtest(D, I, start, end, p):
    bal = p["capital"]; peak = bal; mdd = 0.0
    pnls, gw, gl, wins = [], 0.0, 0.0, 0
    side_stats = {1: [0, 0.0], -1: [0, 0.0]}   # [nb trades, pnl cumulé]
    i = max(start, 200)
    while i < end - 2:
        side = signal(I, D, i, p)
        if side == 0:
            i += 1; continue

        entry = D["o"][i + 1] * (1 + side * p["slip"])      # entrée à l'ouverture suivante
        risk = p["sl_atr"] * I["atr"][i]
        sl = entry - side * risk
        tp = entry + side * risk * p["rr"]
        qty = min(bal * p["risk"] / risk, bal / entry)      # pas de levier
        last = min(i + 1 + p["max_hold"], end - 1)
        exit_p, j = None, last
        for j in range(i + 1, last + 1):
            if side == 1:
                if D["l"][j] <= sl: exit_p = min(sl, D["o"][j]); break
                if D["h"][j] >= tp: exit_p = tp; break
            else:
                if D["h"][j] >= sl: exit_p = max(sl, D["o"][j]); break
                if D["l"][j] <= tp: exit_p = tp; break
        if exit_p is None:
            exit_p = D["c"][last]
        exit_p *= (1 - side * p["slip"])

        hours = j - i
        pnl = (qty * side * (exit_p - entry)
               - qty * (entry + exit_p) * p["fee"]
               - qty * entry * p["funding"] * hours / 8)
        bal += pnl
        pnls.append(pnl)
        side_stats[side][0] += 1; side_stats[side][1] += pnl
        if pnl > 0: wins += 1; gw += pnl
        else: gl += -pnl
        peak = max(peak, bal); mdd = max(mdd, (peak - bal) / peak)
        i = j + 1

    n = len(pnls)
    return dict(
        trades=n, wins=wins, winrate=wins / n * 100 if n else 0,
        pf=gw / gl if gl else float("inf"),
        expect=sum(pnls) / n if n else 0,
        balance=bal, ret=(bal / p["capital"] - 1) * 100, mdd=mdd * 100,
        bh=(D["c"][end - 1] / D["c"][max(start, 200)] - 1) * 100,
        longs=side_stats[1], shorts=side_stats[-1],
    )

def show(title, r):
    print(f"\n===== {title} =====")
    print(f"Trades: {r['trades']} | Gagnants: {r['wins']} ({r['winrate']:.1f}%)")
    print(f"  ↳ LONG : {r['longs'][0]} trades, PnL {r['longs'][1]:+.2f}$")
    print(f"  ↳ SHORT: {r['shorts'][0]} trades, PnL {r['shorts'][1]:+.2f}$")
    print(f"Profit factor: {r['pf']:.2f} | Espérance/trade: {r['expect']:.2f}$")
    print(f"Capital final: {r['balance']:.2f}$ ({r['ret']:+.1f}%) | Max drawdown: {r['mdd']:.1f}%")
    print(f"Buy & Hold sur la période: {r['bh']:+.1f}%")

# ------------------------------------------------------------------- MAIN
if __name__ == "__main__":
    rows = fetch()
    D = dict(o=[r[1] for r in rows], h=[r[2] for r in rows],
             l=[r[3] for r in rows], c=[r[4] for r in rows])
    I = dict(e50=ema(D["c"], 50), e200=ema(D["c"], 200),
             rsi=rsi_wilder(D["c"]), atr=atr_wilder(D["h"], D["l"], D["c"]))
    n = len(D["c"]); split = int(n * 0.7)

    show("LONG seulement", backtest(D, I, 0, n, {**BASE, "allow_short": False}))
    show("SHORT seulement", backtest(D, I, 0, n, {**BASE, "allow_long": False}))
    show("LONG + SHORT", backtest(D, I, 0, n, BASE))

    best, best_p = None, None
    for sl_atr in (1.0, 1.5, 2.0):
        for rr in (1.5, 2.0, 3.0):
            for rsi_hi in (45, 50):
                p = {**BASE, "sl_atr": sl_atr, "rr": rr, "rsi_hi": rsi_hi}
                r = backtest(D, I, 0, split, p)
                if r["trades"] >= 10 and (best is None or r["ret"] > best["ret"]):
                    best, best_p = r, p
    if best_p:
        print("\nMeilleurs paramètres (train):",
              {k: best_p[k] for k in ("sl_atr", "rr", "rsi_hi")})
        show("TRAIN (70 %)", best)
        show("TEST hors-échantillon (30 %)", backtest(D, I, split, n, best_p))
        print("\n⚠️ Seul le résultat TEST compte. S'il est mauvais, la stratégie est sur-optimisée.")
    else:
        print("\nPas assez de trades pour optimiser.")
