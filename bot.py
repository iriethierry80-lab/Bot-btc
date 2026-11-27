import os
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler

# Faux serveur web pour Render gratuit
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"Bot is running!")
    def log_message(self, *args):
        pass

def run_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()

threading.Thread(target=run_server, daemon=True).start()
import time
import requests
import os
TOKEN = os.environ.get("TOKEN")
CHAT_ID = os.environ.get("CHAT_ID")
def get_prix(symbol):
    url = f"https://api.binance.com/api/v3/klines?symbol={symbol}&interval=15m&limit=100"
    data = requests.get(url).json()
    closes = [float(x[4]) for x in data]
    return closes

def calc_rsi(closes, period=14):
    gains = 0
    losses = 0
    for i in range(1, period+1):
        diff = closes[-period-1+i] - closes[-period-2+i]
        if diff > 0:
            gains += diff
        else:
            losses += -diff
    gains /= period
    losses /= period
    if losses == 0:
        return 100
    rs = gains / losses
    return 100 - (100 / (1 + rs))

def calc_ema(closes, period):
    k = 2 / (period + 1)
    ema = closes[0]
    for p in closes[1:]:
        ema = p * k + ema * (1 - k)
    return ema

def analyser(symbol, nom):
    closes = get_prix(symbol)
    prix = closes[-1]
    ema9 = calc_ema(closes, 9)
    ema21 = calc_ema(closes, 21)
    r = calc_rsi(closes)
    signal = None
    tp = 0
    sl = 0
    if ema9 > ema21 and r > 50:
        signal = "🟢 ACHAT"
        tp = prix * 1.02
        sl = prix * 0.99
    elif ema9 < ema21 and r < 50:
        signal = "🔴 VENTE"
        tp = prix * 0.98
        sl = prix * 1.01
    if signal:
        msg = f"{signal} {nom} a {round(prix,2)} $\nRSI: {round(r,1)}\nEMA9: {round(ema9,1)} | EMA21: {round(ema21,1)}\n\n🎯 Take Profit: {round(tp,2)} $\n🛑 Stop Loss: {round(sl,2)} $"
        requests.get(f"https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={CHAT_ID}&text={msg}")
        print(f"Signal envoye {nom} {signal}")
    else:
        print(f"Pas de signal {nom} - Prix {round(prix,2)} RSI {round(r,1)}")

requests.get(f"https://api.telegram.org/bot{TOKEN}/sendMessage?chat_id={CHAT_ID}&text=✅ Bot V2 sur Render demarre ! BTC + ETH + TP/SL")
print("Bot V2 demarre...")

while True:
    try:
        analyser("BTCUSDT", "BTC")
        analyser("ETHUSDT", "ETH")
    except Exception as e:
        print(f"Erreur: {e}")
    time.sleep(300)
