import urllib.request
urls = [
    'https://www.google.com',
    'https://finance.yahoo.com',
    'https://query1.finance.yahoo.com/v7/finance/download/AAPL?period1=0&period2=9999999999&interval=1d&events=history',
]
for url in urls:
    try:
        print('URL:', url)
        with urllib.request.urlopen(url, timeout=10) as r:
            print(' status', r.status)
            print(' content-type', r.getheader('content-type'))
            data = r.read(100)
            print(' bytes', len(data), repr(data[:80]))
    except Exception as e:
        print('ERROR', type(e).__name__, e)
