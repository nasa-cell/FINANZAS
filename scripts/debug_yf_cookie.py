import os
import re
import requests
from datetime import datetime

os.chdir(os.path.dirname(os.path.abspath(__file__)))
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
    'Connection': 'keep-alive',
}
session = requests.Session()
session.headers.update(headers)
for ticker in ['AAPL']:
    quote_url = f'https://finance.yahoo.com/quote/{ticker}'
    print('Quote URL:', quote_url)
    resp = session.get(quote_url, timeout=15)
    print('quote status', resp.status_code)
    print('cookies after quote', session.cookies.get_dict())
    text = resp.text
    m = re.search(r'"CrumbStore":\{"crumb":"(?P<crumb>[^"]+)"\}', text)
    if not m:
        m = re.search(r'"crumb":"(?P<crumb>[^"]+)"', text)
    print('crumb found', bool(m))
    if m:
        crumb = m.group('crumb').encode('utf-8').decode('unicode_escape')
        print('crumb', crumb)
    else:
        print('no crumb')
        continue
    start = int(datetime.now().timestamp()) - 5*365*24*3600
    end = int(datetime.now().timestamp())
    download_url = f'https://query1.finance.yahoo.com/v7/finance/download/{ticker}?period1={start}&period2={end}&interval=1d&events=history&crumb={crumb}'
    print('download_url', download_url)
    headers2 = headers.copy()
    headers2.update({'Referer': quote_url, 'Origin': 'https://finance.yahoo.com'})
    resp2 = session.get(download_url, headers=headers2, timeout=30)
    print('download status', resp2.status_code)
    print('cookies after download', session.cookies.get_dict())
    print('content len', len(resp2.content))
    print('content head', resp2.text[:200])
