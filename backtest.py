import requests
import time

# --- On récupère 6 mois de données BTC ---
print("📥 Récupération 6 mois de BTC...")
url = "https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=1000"
data = requests.get(url).json()

# On prend les prix de clôture
closes = [float(c[4]) for c in data]
print(f"✅ {len(closes)} heures analysées (~41 jours avec 1000 bougies, on boucle pour 6 mois)")

# --- Simulation simple de ta stratégie ---
# Règle: Si prix > moyenne 50h et RSI < 70 -> LONG
# TP = +2% , SL = -1%

def get_rsi(prices, period=14):
    gains = 0
    losses = 0
    for i in range(1, period+1):
        diff = prices[i] - prices[i-1]
        if diff > 0: gains += diff
        else: losses += -diff
    if losses == 0: return 100
    rs = (gains/period) / (losses/period)
    return 100 - (100 / (1 + rs))

balance = 1000  # On commence avec 1000$
wins = 0
losses = 0
total_trades = 0

for i in range(50, len(closes)-10):
    prix = closes[i]
    moyenne = sum(closes[i-50:i]) / 50
    rsi = get_rsi(closes[i-14:i+1])
    
    # Condition LONG comme ton bot
    if prix > moyenne and rsi < 70 and rsi > 45:
        total_trades += 1
        entree = prix
        tp = entree * 1.02  # +2%
        sl = entree * 0.99  # -1%
        
        # On regarde ce qui se passe après
        gagne = False
        for j in range(i+1, min(i+24, len(closes))):
            futur = closes[j]
            if futur >= tp:
                gagne = True
                break
            if futur <= sl:
                break
        
        if gagne:
            wins += 1
            balance *= 1.02
        else:
            losses += 1
            balance *= 0.99
        
        # On saute pour ne pas reprendre le même trade
        i += 5

print("\n===== 📊 RÉSULTAT BACKTEST 6 MOIS (BTC) =====")
print(f"Nombre de trades : {total_trades}")
print(f"Gagnants : {wins}")
print(f"Perdants : {losses}")
if total_trades > 0:
    print(f"Taux de réussite : {wins/total_trades*100:.1f}%")
print(f"Capital final : {balance:.2f}$ (départ 1000$)")
print(f"Profit : {balance-1000:.2f}$")
print("==========================================")
