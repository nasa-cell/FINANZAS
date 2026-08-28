import os
import sys
sys.path.insert(0, os.getcwd())
import urllib.request
import yfinance as yf
print('cwd', os.getcwd())
print('path0', sys.path[0])
try:
    with urllib.request.urlopen('https://query1.finance.yahoo.com/v7/finance/download/AAPL?period1=0&period2=9999999999&interval=1d&events=history', timeout=10) as r:
        print('network status', r.status)
        print('network headers', r.getheader('content-type'))
        data = r.read(200)
        print('first bytes', data[:100])
except Exception as e:
    print('network error', repr(e))
for ticker in ['AAPL', 'MSFT', 'TSLA', 'AMZN', 'GOOGL']:
    print('\nTesting', ticker)
    try:
        df = yf.download(ticker, period='5y', interval='1d', auto_adjust=True, progress=False, threads=False)
        print('shape', df.shape, 'empty', df.empty)
        if not df.empty:
            print(df.head(1).to_dict())
    except Exception as e:
        print('error', repr(e))
