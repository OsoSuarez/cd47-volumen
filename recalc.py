import csv, json, re, sys, os, datetime
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
DATOS = os.path.join(HERE, 'datos')
FECHA = sys.argv[1] if len(sys.argv) > 1 else datetime.date.today().isoformat()

def read_csv(path):
    with open(path, encoding='utf-8-sig', newline='') as f:
        rows = list(csv.reader(f))
    return [h.strip() for h in rows[0]], rows[1:]

def _norm(s):
    return re.sub(r'[\s_]+', '', s).lower()

# alias por si la planilla cambia los encabezados (ej. export nuevo de CORDENADAS en snake_case)
ALIAS = {'capacidadcubica': ['capcubica'], 'pesomax': ['cappeso']}

def col(H, *names):
    low = [_norm(n) for n in names]
    low += [a for n in low for a in ALIAS.get(n, [])]
    for i, h in enumerate(H):
        if _norm(h) in low:
            return i
    return -1

def get(r, i):
    return r[i].strip() if 0 <= i < len(r) else ''

def pnum(s):
    s = str(s or '').strip()
    if not s:
        return None
    s = re.sub(r'[.,](?=\d{3}(\D|$))', '', s).replace(',', '.')
    try:
        return float(s)
    except ValueError:
        return None

def is_one(v):
    try:
        return float(str(v).strip().replace(',', '.')) == 1  # acepta 1, 01, 1.0
    except ValueError:
        return False

def is_yes(v):
    return bool(re.match(r'^(true|1|verdadero|si|sí|x)$', v.strip(), re.I))

def excl(z):
    return bool(re.search(r'MRM|COMBI|BIN|CNC', z.upper()))

def difer(z, u):
    return 'DIFEREN' in (z + ' ' + u).upper()

def pool(tp):
    tp = tp.upper()
    return 'CON' if tp == 'CONMFC' else tp

# 1) Coordenadas: picking (Piso = 1), libres (E) por pool
H, rows = read_csv(os.path.join(DATOS, 'CORDENADAS.csv'))
iu, itp, ip = col(H, 'Ubicacion'), col(H, 'TipoProducto'), col(H, 'Piso')
isel, iz = col(H, 'Seleccion'), col(H, 'Zona piso')
if min(iu, itp, ip) < 0:
    sys.exit('Faltan columnas en CORDENADAS (Ubicacion, TipoProducto, Piso)')
picks, E, CAPU = {}, defaultdict(int), {}
icap, itipo = col(H, 'Capacidad Cubica'), col(H, 'Tipo')
for r in rows:
    u = get(r, iu)
    if not u or not is_one(get(r, ip)):
        continue
    z = get(r, iz)
    if excl(z) or difer(z, u):
        continue
    tp = get(r, itp).upper()
    picks[u] = tp
    # 1000 es el valor por defecto de la planilla, no una medicion: se trata como sin dato
    c = pnum(get(r, icap)) if icap >= 0 else None
    # Solo ubicaciones de picking de verdad: Tipo = picking y fuera las de ALMACENAMIENTO MFC
    # La columna Tipo de la planilla es =IF(<col>=1;"picking";...) y quedo apuntando a otra columna
    # cuando cambio el export (dic-2026). Como aca ya filtramos Piso = 1, no dependemos de Tipo.
    es_pick = not tp.startswith('ALMACENAMIENTO')
    if es_pick:
        CAPU[u] = c if (c is not None and c > 0 and c != 1000) else None
    if not is_yes(get(r, isel)):
        E[pool(tp)] += 1

if len(picks) < 1000:
    sys.exit('CORDENADAS sin ubicaciones de picking (leidas: %d). Revisar columnas Piso (debe ser 1), Zona piso y Tipo; no se publica para no pisar el tablero con datos vacios.' % len(picks))

# 1b) Diagnostico de volumetria de ubicaciones (solo imprime, no cambia nada)
try:
    from collections import Counter
    icc, ipm, ioc, itip, icant = col(H, 'Capacidad Cubica'), col(H, 'Peso Max'), col(H, 'Ocupacion'), col(H, 'Tipo'), col(H, 'CANT SKUS')
    cc_all, cc_pick, cc_tp, tipos = Counter(), Counter(), defaultdict(Counter), Counter()
    for r in rows:
        v = get(r, icc)
        cc_all[v] += 1
        tipos[get(r, itip)] += 1
        if is_one(get(r, ip)) and get(r, iu) in picks:
            cc_pick[v] += 1
            cc_tp[get(r, itp).upper()][v] += 1
    print('DIAG Capacidad Cubica (todas):', cc_all.most_common(12))
    print('DIAG Capacidad Cubica (picking):', cc_pick.most_common(12))
    print('DIAG Tipo:', tipos.most_common(8))
    print('DIAG Peso Max:', Counter(get(r, ipm) for r in rows).most_common(8))
    for tp, c in sorted(cc_tp.items(), key=lambda x: -sum(x[1].values()))[:40]:
        print('DIAG CC por grupo', tp, sum(c.values()), c.most_common(4))
except Exception as e:
    print('DIAG error', e)

# 2) Inventario: stock picking por SKU y posiciones ocupadas (F) por pool
H, rows = read_csv(os.path.join(DATOS, 'REFERENCIA.csv'))
ie, isa, iu = col(H, 'EAN'), col(H, 'Saldo'), col(H, 'Ubicacion')
iz, ia = col(H, 'Zona', 'Zona piso'), col(H, 'Area')
if min(ie, isa, iu) < 0:
    sys.exit('Faltan columnas en REFERENCIA (EAN, Saldo, Ubicacion)')
STK, occ = defaultdict(float), defaultdict(float)
for r in rows:
    sku = int(re.sub(r'\D', '', get(r, ie)) or 0)
    if not sku:
        continue
    u, z = get(r, iu), get(r, iz)
    if excl(z) or difer(z, u):
        continue
    sal = pnum(get(r, isa))
    if sal is None:
        continue
    # Stock de picking = filas con Area = Picking en REFERENCIA (mismo criterio que la col. E del Sheet
    # MINIMOS ACTUALES). Antes se tomaba toda ubicacion de Piso 1 y se inflaba ~45% con pallets que
    # REFERENCIA clasifica como almacenamiento.
    if ia >= 0 and get(r, ia).strip().lower() == 'picking':
        STK[sku] += sal
    elif ia < 0 and u in picks:
        STK[sku] += sal
    if u in picks:
        occ[u] += sal
F = defaultdict(int)
for u, s in occ.items():
    if s > 0:
        F[pool(picks[u])] += 1

# 2a) Capacidad cubica de picking por SKU: suma de sus ubicaciones de Piso 1,
# repartiendo cada ubicacion compartida en partes iguales entre sus SKUs.
skus_u = defaultdict(set)
for r in rows:
    sku = int(re.sub(r'\D', '', get(r, ie)) or 0)
    u, z = get(r, iu), get(r, iz)
    if not sku or u not in CAPU or excl(z) or difer(z, u):
        continue
    skus_u[u].add(sku)
UB = defaultdict(lambda: [0.0, 0, 0])
for u, ss in skus_u.items():
    c = CAPU.get(u)
    for sku in ss:
        x = UB[sku]
        x[1] += 1
        if c:
            x[0] += c / len(ss)
            x[2] += 1
print('UBIC: %d SKUs con ubicacion de picking · %d con capacidad real en todas sus ubicaciones' %
      (len(UB), sum(1 for x in UB.values() if x[2] == x[1] and x[1] > 0)))


# 2c) Zonas (prefijo de la ubicacion: G, F, A, REF, CON...): ocupacion de posiciones de picking y zona de cada SKU
def zona_de(u):
    m_ = re.match(r'[A-Za-z]+', u or '')
    return m_.group(0).upper() if m_ else ''
_zt, _zo = defaultdict(int), defaultdict(int)
for u in CAPU:
    z_ = zona_de(u)
    if z_:
        _zt[z_] += 1
        if occ.get(u, 0) > 0:
            _zo[z_] += 1
ZOCC = {z_: round(_zo[z_] / t_, 4) for z_, t_ in _zt.items() if t_ >= 30}
ZSKU = {}
_ia = col(H, 'Area')
_H2, _rows2 = read_csv(os.path.join(DATOS, 'REFERENCIA.csv'))
for r_ in _rows2:
    if _ia >= 0 and get(r_, _ia).strip().lower() != 'picking':
        continue
    s_ = int(re.sub(r'\D', '', get(r_, ie)) or 0)
    u_ = get(r_, iu)
    if s_ and u_ in CAPU and s_ not in ZSKU:
        ZSKU[s_] = zona_de(u_)
print('ZONAS ocupacion picking:', sorted(ZOCC.items(), key=lambda x: -_zt[x[0]])[:12], '· SKUs con zona:', len(ZSKU))

# 2b) Almacenamiento (Area = almacenamiento) y cruce sync_id -> SKU para la solapa de reabasto
ALM, SYNC = defaultdict(float), {}
isync, ia2 = col(H, 'sync_id'), ia
for r in rows:
    sku = int(re.sub(r'\D', '', get(r, ie)) or 0)
    if not sku:
        continue
    sal = pnum(get(r, isa))
    if sal is not None and get(r, ia2).strip().lower() == 'almacenamiento':
        ALM[sku] += sal
    sy = re.sub(r'\D', '', get(r, isync))
    if sy and int(sy) not in SYNC:
        SYNC[int(sy)] = sku
print('ALM SKUs: %d · cruce sync->SKU: %d' % (len(ALM), len(SYNC)))

# 3) Grupos de la plantilla y ocupación por grupo
tpl = open(os.path.join(HERE, 'tpl3.html'), encoding='utf-8').read()
m = re.search(r'^const GROUPS=(\{.*\});$', tpl, re.M)
if not m:
    sys.exit('No encontré const GROUPS en tpl3.html')
GROUPS = json.loads(m.group(1))
OCC, OCUP = {}, {}
for g in GROUPS:
    p = pool(g)
    e, f = E.get(p, 0), F.get(p, 0)
    OCC[g] = {'E': e, 'F': f}
    OCUP[g] = (f / e) if e > 0 else None

def as_json(v):
    return json.dumps(v, ensure_ascii=False, separators=(',', ':'))

def patch(txt, name, obj):
    new = 'let %s=%s;' % (name, as_json(obj))
    txt, n = re.subn(r'^let ' + name + r'=.*$', lambda _: new, txt, count=1, flags=re.M)
    if n != 1:
        sys.exit('No encontré let %s en tpl3.html' % name)
    return txt

stk_out = {str(k): (int(v) if float(v).is_integer() else v) for k, v in STK.items() if v > 0}
tpl = patch(tpl, 'STK', stk_out)
tpl = patch(tpl, 'OCC', OCC)
tpl = patch(tpl, 'OCUP', OCUP)

# Ocupación del Sheet de operación (datos/OCUPACION.csv). Pisa los valores previos solo en los grupos con dato válido.
def _num(x):
    try:
        return float(str(x).replace(',', '.').replace('%', '').strip())
    except Exception:
        return None
_m = re.search(r'^const OCUP_SHEET=(\{.*\});$', tpl, re.M)
_prev = json.loads(_m.group(1)) if _m else {}
_new = dict(_prev)
_ops = os.path.join(HERE, 'datos', 'OCUPACION.csv')
_upd = 0
if os.path.exists(_ops):
    for row in csv.reader(open(_ops, encoding='utf-8')):
        if not any(c.strip() for c in row):
            if _upd >= 10:
                break  # fin del bloque PICKING: abajo viene ALMACENAMIENTO, con grupos de otro significado
            continue
        if len(row) < 3 or not row[0].strip():
            continue
        g = row[0].strip().upper()
        tot, occ = _num(row[1]), _num(row[2])
        if tot and tot > 0 and occ is not None and occ >= 0 and occ / tot <= 5:
            _new[g] = round(occ / tot, 4)
            _upd += 1
print('OCUPACION grupos:', {g_: round(v_*100, 1) for g_, v_ in _new.items() if g_ in ('PM','BEB1','BEB2','DES1','DES2','DES3','SNA','MAS1','MAS2','CH1')})
print('Ocupación del Sheet de operación: %d grupos actualizados, %d en total' % (_upd, len(_new)))
if _m:
    tpl = tpl.replace(_m.group(0), 'const OCUP_SHEET=' + as_json(_new) + ';', 1)
alm_out = {str(k): (int(v) if float(v).is_integer() else v) for k, v in ALM.items() if v > 0}
tpl = patch(tpl, 'ALM', alm_out)
tpl = patch(tpl, 'SYNC', {str(k): v for k, v in SYNC.items()})
try:
    _pj = json.loads(open(os.path.join(HERE, 'pallet.json'), encoding='utf-8').read())
except Exception as _e:
    _pj = {}
    print('AVISO sin pallet.json', _e)
print('PALLET: %d SKUs con unidades por pallet' % len(_pj))
tpl = patch(tpl, 'PALLET', _pj)
try:
    _mq = json.loads(open(os.path.join(HERE, 'mbq.json'), encoding='utf-8').read())
except Exception as _e:
    _mq = {}
    print('AVISO sin mbq.json', _e)
print('MBQ: %d SKUs con Master Box Quantity (volumetria)' % len(_mq))
tpl = patch(tpl, 'MBQ', _mq)
tpl = patch(tpl, 'ZOCC', ZOCC)
tpl = patch(tpl, 'ZSKU', {str(k): v for k, v in ZSKU.items()})
tpl = patch(tpl, 'UBIC', {str(k): [round(v[0]), v[1], v[2]] for k, v in UB.items()})
CAPG = defaultdict(lambda: [0, 0])
for u, c in CAPU.items():
    g = picks.get(u, '') or ''
    CAPG[g][0] += 1
    if c:
        CAPG[g][1] += 1
tpl = patch(tpl, 'CAPG', dict(CAPG))
tpl, n = re.subn(r'id="invFecha" value="\d{4}-\d{2}-\d{2}"', 'id="invFecha" value="%s"' % FECHA, tpl, count=1)
if n != 1:
    sys.exit('No encontré el campo de fecha')

def build_vl():
    H, rows = read_csv(os.path.join(DATOS, 'V L.csv'))
    isku, igrp, ivol = col(H, 'productoEAN'), col(H, 'Codigo Grupo'), col(H, 'volumen')
    imin, imax, iemp, inm = col(H, 'Stock Min'), col(H, 'Stock Max'), col(H, 'Cantidad Empaque'), col(H, 'descripcion')
    miss = [n for n, i in [('productoEAN', isku), ('Codigo Grupo', igrp), ('Stock Min', imin), ('Stock Max', imax)] if i < 0]
    if miss:
        sys.exit('Faltan columnas en V L: ' + ', '.join(miss))
    def num(r, i):
        v = pnum(get(r, i)) if i >= 0 else None
        if v is None:
            return None
        return int(v) if float(v).is_integer() else v
    out = {}
    for r in rows:
        sku = int(re.sub(r'\D', '', get(r, isku)) or 0)
        if not sku or sku in out:
            continue
        out[sku] = [get(r, igrp) or 'SIN GRUPO', num(r, ivol), num(r, imin), num(r, imax), num(r, iemp), get(r, inm)]
    if not out:
        sys.exit('La pestaña V L no tiene SKUs')
    # Empaque valido: 1..100.000. Valores como 2147483647 (maximo entero) son basura del Sheet y rompen el Max del RXM.
    malos = {k: v[4] for k, v in out.items() if v[4] is not None and (v[4] <= 0 or v[4] > 100000)}
    for k in malos:
        out[k][4] = None
    if malos:
        print('AVISO V L: %d SKUs con Cantidad Empaque invalida (se ignora): %s' % (len(malos), ', '.join('%s=%s' % kv for kv in list(malos.items())[:20])))
    return out

base = open(os.path.join(HERE, 'base.json'), encoding='utf-8').read()
if os.path.exists(os.path.join(DATOS, 'V L.csv')):
    vl = as_json(build_vl())
    print('V L: %d SKUs' % len(json.loads(vl)))
try:
    _vj = json.loads(vl)
    from collections import Counter as _C
    print('ZSKU zonas:', _C(ZSKU.values()).most_common(15))
    for _z in ('G', 'F', 'A'):
        _c, _u = defaultdict(int), defaultdict(float)
        for _s, _zz in ZSKU.items():
            if _zz == _z:
                _g = (_vj.get(str(_s)) or ['SIN GRUPO'])[0]
                _c[_g] += 1
                _u[_g] += STK.get(_s, 0)
        print('GRUPOS EN ZONA %s: %d SKUs ->' % (_z, sum(_c.values())), ' | '.join('%s %d sku %d u' % (g_, n_, _u[g_]) for g_, n_ in sorted(_c.items(), key=lambda x: -x[1])[:10]))
except Exception as e_:
    print('GRUPOS EN ZONA error', e_)
else:
    vl = open(os.path.join(HERE, 'vl.json'), encoding='utf-8').read()
from datetime import datetime
from zoneinfo import ZoneInfo
RUN_AT = datetime.now(ZoneInfo('America/Argentina/Buenos_Aires')).strftime('%d/%m/%Y %H:%M')
tpl = tpl.replace('__RUN_AT__', RUN_AT)
out = tpl.replace('__BASE__', base).replace('__VL__', vl)
with open(os.path.join(HERE, 'volumen_futuro.html'), 'w', encoding='utf-8') as f:
    f.write(out)

con_stock = len(stk_out)
print('Fecha: %s' % FECHA)
print('SKUs con stock picking > 0: %d' % con_stock)
print('Posiciones picking libres (E): %d · ocupadas (F): %d' % (sum(E.values()), sum(F.values())))
print('Archivo generado: volumen_futuro.html')
