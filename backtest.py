import requests, time
print("📥 Récupération V6 LONG+SHORT...")
all_closes=[]
end_time=int(time.time()*1000)
for i in range(6):
    url=f"https://api.binance.us/api/v3/klines?symbol=BTCUSDT&interval=1h&limit=1000&endTime={end_time}"
    data=requests.get(url).json()
    closes=[float(c[4]) for c in data]
    all_closes=closes+all_closes
    end_time=int(data[0][0])-1
    time.sleep(1)
closes=all_closes
print(f"✅ Total: {len(closes)} heures")

def get_rsi(prices, period=14):
    gains=losses=0
    for i in range(1, period+1):
        d=prices[i]-prices[i-1]
        if d>0: gains+=d
        else: losses+=-d
    if losses==0: return 100
    rs=(gains/period)/(losses/period)
    return 100-(100/(1+rs))

balance=1000; wins=losses=0; trades=0
i=200
while i < len(closes)-50:
    prix=closes[i]
    ema50=sum(closes[i-50:i])/50
    ema200=sum(closes[i-200:i])/200
    rsi=get_rsi(closes[i-14:i+1])
    signal=0 # 1=LONG, -1=SHORT

    if prix > ema50 > ema200 and 30 <= rsi <= 45:
        signal=1
    elif prix < ema50 < ema200 and 55 <= rsi <= 70:
        signal=-1

    if signal!=0:
        trades+=1
        if signal==1:
            tp=prix*1.015; sl=prix*0.985
        else:
            tp=prix*0.985; sl=prix*1.015
        gagne=False
        for j in range(i+1, min(i+48, len(closes))):
            if signal==1 and closes[j]>=tp: gagne=True; break
            if signal==1 and closes[j]<=sl: break
            if signal==-1 and closes[j]<=tp: gagne=True; break
            if signal==-1 and closes[j]>=sl: break
        if gagne: wins+=1; balance*=1.015
        else: losses+=1; balance*=0.985
        i+=24
    else:
        i+=1

print("\n===== 📊 RÉSULTAT V6 LONG+SHORT =====")
print(f"Trades: {trades}")
print(f"Gagnants: {wins} | Perdants: {losses}")
if trades>0: print(f"Réussite: {wins/trades*100:.1f}%")
print(f"Capital: {balance:.2f}$ (départ 1000$)")
print(f"Profit: {balance-1000:.2f}$")
print("==================================")
