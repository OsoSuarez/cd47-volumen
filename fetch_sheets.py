import csv, json, os, sys, urllib.error, urllib.parse, urllib.request

SHEET_ID = '12UIdXUSc0S6LZibwD_N2zJvDxlehZ_tvVWmrJLjA7E8'
KEY = os.environ.get('GS_KEY', '').strip()
if not KEY:
    sys.exit('GS_KEY está vacío: revisá el secreto en Settings > Secrets and variables > Actions.')
os.makedirs('datos', exist_ok=True)
for sheet in ['CORDENADAS', 'REFERENCIA', 'V L']:
    qs = urllib.parse.urlencode({'key': KEY, 'valueRenderOption': 'FORMATTED_VALUE'})
    url = f"https://sheets.googleapis.com/v4/spreadsheets/{SHEET_ID}/values/{urllib.parse.quote(sheet)}?{qs}"
    try:
        with urllib.request.urlopen(url, timeout=300) as r:
            rows = json.load(r).get('values', [])
    except urllib.error.HTTPError as e:
        body = e.read().decode('utf-8', 'replace')
        try:
            msg = json.loads(body)['error']['message']
        except Exception:
            msg = body[:300]
        sys.exit(f'{sheet}: HTTP {e.code} de Google: {msg.replace(KEY, "***")}')
    with open(f'datos/{sheet}.csv', 'w', encoding='utf-8', newline='') as f:
        csv.writer(f, quoting=csv.QUOTE_ALL).writerows(rows)
    print(f'{sheet}: {len(rows)} filas')

# Ocupación por grupo del Sheet de operación (solapa SALUD DEPOSITO (OSO)): ubicaciones totales y ocupadas por grupo.
# Si falla, no cortamos la corrida: recalc.py conserva los últimos valores conocidos.
OPS_ID = '1b-vDNG8ZsUtSFvhzMXN-lo5qvvg2CPjmjLq9U1E1pRY'
OPS_RANGE = "'SALUD DEPOSITO (OSO)'!D8:G60"
qs = urllib.parse.urlencode({'key': KEY, 'valueRenderOption': 'UNFORMATTED_VALUE'})
url = f"https://sheets.googleapis.com/v4/spreadsheets/{OPS_ID}/values/{urllib.parse.quote(OPS_RANGE)}?{qs}"
try:
    with urllib.request.urlopen(url, timeout=120) as r:
        rows = json.load(r).get('values', [])
    with open('datos/OCUPACION.csv', 'w', encoding='utf-8', newline='') as fh:
        csv.writer(fh, quoting=csv.QUOTE_ALL).writerows(rows)
    print(f'OCUPACION (SALUD DEPOSITO): {len(rows)} filas')
except Exception as e:
    print('AVISO: no pude leer SALUD DEPOSITO, uso la ocupación anterior:', str(e).replace(KEY, '***')[:200])
