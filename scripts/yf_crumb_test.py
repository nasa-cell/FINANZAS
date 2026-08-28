import os
import re
import requests
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))
print('cwd', os.getcwd())

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
    'Connection': 'keep-alive',
}

session = requests.Session()
session.headers.update(headers)

for ticker in ['AAPL', 'MSFT', 'TSLA', 'AMZN', 'GOOGL']:
    quote_url = f'https://finance.yahoo.com/quote/{ticker}'
    print('\nQuote URL:', quote_url)
    try:
        r = session.get(quote_url, timeout=15)
        print('quote status', r.status_code)
        content = r.text
        crumb_match = re.search(r'"CrumbStore":\{"crumb":"(?P<crumb>[^"]+)"\}', content)
        print('crumb found', bool(crumb_match))
        if not crumb_match:
            print('login required or no crumb present')
            continue
        crumb = crumb_match.group('crumb').encode('utf-8').decode('unicode_escape')
        print('crumb', crumb[:30])
        start = int(datetime(2019, 8, 4).timestamp())
        end = int(datetime.now().timestamp())
        download_url = f'https://query1.finance.yahoo.com/v7/finance/download/{ticker}?period1={start}&period2={end}&interval=1d&events=history&crumb={crumb}'
        print('download url', download_url)
        r2 = session.get(download_url, timeout=30)
        print('download status', r2.status_code)
        print('download len', len(r2.content))
        print('download head', r2.text[:200])
    except Exception as e:
        print('ERROR', type(e).__name__, e)
