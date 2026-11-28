import os, threading, time, requests
from http.server import HTTPServer, BaseHTTPRequestHandler

# --- Faux serveur pour Render gratuit ---
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200); self.end_headers(); self.wfile.write(b"Bot V3 running!")
    def log_message(self, *args): pass

def run_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
threading.Thread(target=run_server, daemon=True).start()

TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")

def send_telegram(msg):
    try:
        requests.post(f"https://api.telegram.org/bot{TOKEN}/sendMessage", data={"chat_id": CHAT_ID, "text": msg}, timeout=10)
    except: pass

def get_rsi(prices, period=14):
    gains = losses = 0
    for i in range(1, period+1):
        d = prices[i]-prices[i-1]
        if d>0: gains+=d
        else: losses+=-d
    if losses==0: return 100
    rs = (gains/period)/(losses/period)
    return 100-(100/(1+rs))

def check():
    try:
        url = "https://api.binance.us/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=250"
        data = requests.get(url, timeout=10).json()
        closes = [float(c[4]) for c in data]
        prix = closes[-1]
        ema50 = sum(closes[-50:])/50
        ema200 = sum(closes[-200:])/200
        rsi = get_rsi(closes[-15:])

        print(f"Prix: {prix:.0f} | EMA50: {ema50:.0f} | EMA200: {ema200:.0f} | RSI: {rsi:.1f}", flush=True)

        # --- STRATÉGIE V3 : Que les bons trades ---
        # 1. Tendance forte : prix > EMA50 > EMA200
        # 2. On achète le DIP : RSI entre 30 et 45 (pas cher, pas en haut)
        # 3. On ne trade pas si RSI > 60 (trop cher)
        if prix > ema50 > ema200 and 30 <= rsi <= 45:
            tp = prix*1.03
            sl = prix*0.99
            send_telegram(f"🟢 SIGNAL V3 BTC\nPrix: {prix:.0f}$\nRSI: {rsi:.1f} (Dip)\nTendance: FORTE ✅\nTP: {tp:.0f}$ (+3%)\nSL: {sl:.0f}$ (-1%)")
            print("SIGNAL ENVOYÉ", flush=True)
            return True
        return False
    except Exception as e:
        print(f"Erreur: {e}", flush=True)
        return False

send_telegram("🤖 Bot V3 démarré - Filtres renforcés ✅")
while True:
    if check():
        # Si signal envoyé, on attend 4h pour ne pas spammer
        time.sleep(4*3600)
    else:
        time.sleep(1800) # Vérifie toutes les 30 min
