import requests
import time
url = 'https://query1.finance.yahoo.com/v7/finance/download/AAPL?period1=0&period2=9999999999&interval=1d&events=history'
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
}
for i in range(3):
    try:
        print('Attempt', i+1)
        r = requests.get(url, headers=headers, timeout=15)
        print('status', r.status_code)
        print('len', len(r.content))
        print('first', r.text[:200])
        break
    except Exception as e:
        print('error', repr(e))
        time.sleep(5)
