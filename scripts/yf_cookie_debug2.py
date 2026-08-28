import os
import re
import requests
from datetime import datetime, timedelta

os.chdir(os.path.dirname(os.path.abspath(__file__)))
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
    'Connection': 'keep-alive',
}

session = requests.Session()
session.headers.update(headers)
quote_url = 'https://finance.yahoo.com/quote/AAPL'
resp = session.get(quote_url, timeout=15)
print('quote status', resp.status_code)
print('cookies after quote:')
for cookie in session.cookies:
    print(' ', cookie.name, cookie.value, cookie.domain, cookie.path, cookie.secure, cookie.expires)

text = resp.text
m = re.search(r'"CrumbStore":\{"crumb":"(?P<crumb>[^"]+)"\}', text)
if not m:
    m = re.search(r'"crumb":"(?P<crumb>[^"]+)"', text)
print('crumb found', bool(m))
if m:
    crumb = m.group('crumb').encode('utf-8').decode('unicode_escape')
    print('crumb', crumb)
start = int((datetime.now() - timedelta(days=5*365)).timestamp())
end = int(datetime.now().timestamp())
dl_url = f'https://query1.finance.yahoo.com/v7/finance/download/AAPL?period1={start}&period2={end}&interval=1d&events=history&crumb={crumb}'
print('download_url', dl_url)
headers2 = headers.copy()
headers2.update({'Referer': quote_url, 'Origin': 'https://finance.yahoo.com'})
r2 = session.get(dl_url, headers=headers2, timeout=30)
print('download status', r2.status_code)
print('dl cookies:')
for cookie in session.cookies:
    print(' ', cookie.name, cookie.value, cookie.domain, cookie.path, cookie.secure, cookie.expires)
print('content head', r2.text[:200])
