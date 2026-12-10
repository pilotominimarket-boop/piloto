"""Enlace: piloto de un comercio. Python 3.10+, SQLite, OCR local opcional."""
import os, json, sqlite3, secrets, hmac, base64, hashlib, datetime, argparse, tempfile, subprocess, threading, shutil, re, csv, io, time, urllib.request, urllib.error
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('ENLACE_DATA',str(ROOT/'datos'))).resolve()
MAX=15*1024*1024
EMPTY=dict(products=[],needs={},ops=[],movements=[],requests=[],aliases={},log=[],offers=[],shop='Mi comercio')
LOCK=threading.RLock()
PIN_TRIES={}
ADMIN_PIN=''
LOOKUP_LOCK=threading.Lock()
LOOKUP_TIMES=[]
SEED=ROOT/'catalogo_chile.csv'

def seed_catalog():
    if not SEED.exists(): raise SystemExit('Falta catalogo_chile.csv')
    with SEED.open(encoding='utf-8-sig',newline='') as f:
        rows=[(r['codigo'].strip(),r['nombre'].strip(),r.get('marca',''),r.get('formato',''),'Open Food Facts (ODbL)') for r in csv.DictReader(f) if re.fullmatch(r'[0-9]{8,14}',r.get('codigo','').strip()) and r.get('nombre','').strip()]
    with LOCK,db() as c:
        c.executemany('INSERT OR IGNORE INTO reference_catalog VALUES(?,?,?,?,?)',rows);c.commit()
        count=c.execute('SELECT COUNT(*) FROM reference_catalog').fetchone()[0]
    print(f'Catálogo de referencia disponible: {count} productos',flush=True)

def rotate_credentials():
    for name,value in [('clave.txt',secrets.token_urlsafe(24)),('clave_admin.txt',str(secrets.randbelow(90_000_000)+10_000_000))]:
        f=DATA/name; f.write_text(value,encoding='utf-8');os.chmod(f,0o600)
    print('Credenciales locales renovadas. Reinicia el servidor para utilizarlas.')

def db():
    DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    con=sqlite3.connect(DATA/'enlace.sqlite3',timeout=15)
    con.execute('PRAGMA journal_mode=WAL')
    con.execute('CREATE TABLE IF NOT EXISTS state (id INTEGER PRIMARY KEY CHECK(id=1), rev INTEGER NOT NULL, body TEXT NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS originals (hash TEXT PRIMARY KEY, name TEXT, body BLOB, created TEXT)')
    con.execute('CREATE TABLE IF NOT EXISTS metrics (id INTEGER PRIMARY KEY, event TEXT, created TEXT, body TEXT)')
    con.execute('CREATE TABLE IF NOT EXISTS reference_catalog (code TEXT PRIMARY KEY, name TEXT NOT NULL, brand TEXT, size TEXT, source TEXT NOT NULL)')
    con.execute('INSERT OR IGNORE INTO state VALUES(1,0,?)',(json.dumps(EMPTY),));con.commit();return con

def backup(con, force=False):
    folder=DATA/'respaldos';folder.mkdir(mode=0o700,exist_ok=True)
    today=datetime.date.today().isoformat(); dest=folder/(today+('-'+datetime.datetime.now().strftime('%H%M%S%f') if force else '')+'.sqlite3')
    if not dest.exists():
        out=sqlite3.connect(dest);con.backup(out);out.close()
    return dest

def ocr(data,ext):
    from PIL import Image, ImageOps
    import io
    Image.MAX_IMAGE_PIXELS=30_000_000
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'entrada.png'
        with Image.open(io.BytesIO(data)) as im:
            if im.width*im.height>30_000_000: raise ValueError('Imagen demasiado grande')
            im=ImageOps.exif_transpose(im).convert('RGB');im.thumbnail((3000,3000));im.save(p)
        r=subprocess.run(['tesseract',str(p),'stdout','-l','spa+eng','--psm','6'],capture_output=True,text=True,timeout=45)
        if r.returncode: raise RuntimeError('No se pudo leer la imagen. Verifica Tesseract y los idiomas spa/eng.')
        return r.stdout

def extract(data,ext):
    if ext=='.pdf':
        import fitz
        with fitz.open(stream=data,filetype='pdf') as doc:
            if len(doc)>20: raise ValueError('Máximo 20 páginas')
            pages=[];used=False
            for p in doc:
                t=p.get_text(sort=True)
                if len(t.strip())<25:
                    if p.rect.width*p.rect.height>4_000_000: raise ValueError('Página demasiado grande')
                    t=ocr(p.get_pixmap(matrix=fitz.Matrix(1.6,1.6)).tobytes('png'),'.png');used=True
                pages.append(t)
            return '\n'.join(pages)[:250000], 'PDF + OCR' if used else 'PDF texto'
    if ext in ('.png','.jpg','.jpeg','.webp','.bmp','.tif','.tiff'):return ocr(data,ext)[:250000],'OCR local'
    raise ValueError('Formato no admitido para reconocimiento')

def safe_state(s):
    if not isinstance(s,dict):return False
    for k in ('products','ops','movements','requests','log','offers'):
        if not isinstance(s.get(k),list):return False
    if not all(isinstance(s.get(k),dict) for k in ('needs','aliases')):return False
    ids=set()
    for p in s['products']:
        if not isinstance(p,dict) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',str(p.get('id',''))) or p['id'] in ids:return False
        ids.add(p['id'])
        for k in ('price','cost','stock'):
            if not isinstance(p.get(k),(int,float)) or not 0<=p[k]<=1e12:return False
    for o in s['ops']:
        if not isinstance(o,dict) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',str(o.get('id',''))) or not isinstance(o.get('docs'),list) or not isinstance(o.get('receipts'),list):return False
        for d in o['docs']:
            if not isinstance(d,dict) or not re.fullmatch(r'[a-zA-Z0-9_-]{1,80}',str(d.get('id',''))):return False
    return True
class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args):pass # no nombres de documentos ni datos comerciales en consola
    def sendbytes(self,code,b,typ='application/json; charset=utf-8',headers={}):
        self.send_response(code);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(b)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('Referrer-Policy','no-referrer');self.send_header('X-Frame-Options','DENY')
        for k,v in headers.items():self.send_header(k,v)
        self.end_headers();self.wfile.write(b)
    def reply(self,code,o):self.sendbytes(code,json.dumps(o,ensure_ascii=False,allow_nan=False).encode())
    def auth(self):
        a=self.headers.get('Authorization','');expected='Basic '+base64.b64encode(('comercio:'+PASSWORD).encode()).decode()
        if hmac.compare_digest(a,expected):return True
        self.sendbytes(401,b'Acceso a Enlace', 'text/plain; charset=utf-8',{'WWW-Authenticate':'Basic realm="Enlace", charset="UTF-8"'});return False
    def body(self,limit=MAX):
        n=int(self.headers.get('Content-Length','0'))
        if not 0<n<=limit:raise ValueError('Archivo vacío o supera el límite')
        return self.rfile.read(n)
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=='/healthz':return self.reply(200,{'status':'ok'})
        if not self.auth():return
        if path in ('/','/index.html'):return self.sendbytes(200,(ROOT/'index.html').read_bytes(),'text/html; charset=utf-8')
        if path=='/api/catalog/status':
            with db() as c: count=c.execute('SELECT COUNT(*) FROM reference_catalog').fetchone()[0]
            return self.reply(200,{'count':count,'source':'Open Food Facts (ODbL) y catálogos autorizados'})
        if path=='/api/state':
            with db() as c:r,b=c.execute('SELECT rev,body FROM state WHERE id=1').fetchone()
            return self.reply(200,{'revision':r,'state':json.loads(b)})
        if re.fullmatch(r'/api/catalog/[0-9]{8,14}',path):
            code=path.rsplit('/',1)[1]
            with db() as c:r=c.execute('SELECT code,name,brand,size,source FROM reference_catalog WHERE code=?',(code,)).fetchone()
            return self.reply(200,dict(zip(('code','name','brand','size','source'),r)) if r else {})
        if path=='/api/originals':
            with db() as c: rows=c.execute('SELECT hash,name,created FROM originals ORDER BY created DESC').fetchall()
            return self.reply(200,[{'hash':x[0],'name':x[1],'created':x[2]} for x in rows])
        if re.fullmatch('/api/original/[a-f0-9]{64}',path):
            with db() as c:r=c.execute('SELECT name,body FROM originals WHERE hash=?',(path.rsplit('/',1)[1],)).fetchone()
            if r:return self.sendbytes(200,r[1],'application/octet-stream',{'Content-Disposition':'attachment; filename="documento'+re.sub(r'[^a-zA-Z0-9.]','',Path(r[0]).suffix)[:12]+'"'})
        self.reply(404,{'error':'No encontrado'})
    def do_POST(self):
        if not self.auth():return
        # Protege cambios de solicitudes cross-site; el proxy debe conservar Host.
        origin=self.headers.get('Origin');host=self.headers.get('Host','')
        if origin and urlsplit(origin).netloc!=host:return self.reply(403,{'error':'Origen no permitido'})
        if self.headers.get('X-Enlace')!='1':return self.reply(403,{'error':'Solicitud no permitida'})
        try:
            if self.path=='/api/barcode':
                import zxingcpp
                from PIL import Image
                with Image.open(io.BytesIO(self.body(4*1024*1024))) as im:
                    if im.width*im.height>12_000_000:raise ValueError('Imagen demasiado grande')
                    im.thumbnail((1600,1600));codes=zxingcpp.read_barcodes(im.convert('RGB'))
                return self.reply(200,{'codes':[x.text for x in codes if x.valid]})
            if self.path=='/api/catalog/import':
                raw=self.body(20*1024*1024).decode('utf-8-sig');reader=csv.DictReader(io.StringIO(raw),delimiter=';' if ';' in raw.splitlines()[0] else ',');rows=[];bad=0
                for x in reader:
                    code=(x.get('codigo') or '').strip();name=(x.get('nombre') or '').strip()
                    if not re.fullmatch(r'[0-9]{8,14}',code) or not name:bad+=1;continue
                    rows.append((code,name[:200],(x.get('marca') or '')[:120],(x.get('formato') or '')[:120],'Open Food Facts (ODbL)' if x.get('fuente')=='Open Food Facts (ODbL)' else 'Catálogo importado por comercio'))
                if not rows:raise ValueError('CSV sin filas válidas. Usa columnas codigo,nombre,marca,formato; conserva ceros iniciales.')
                with LOCK,db() as c:
                    backup(c);c.executemany('INSERT OR REPLACE INTO reference_catalog VALUES(?,?,?,?,?)',rows);c.commit()
                return self.reply(200,{'imported':len(rows),'invalid':bad})
            if self.path=='/api/catalog/online':
                req=json.loads(self.body(4096));code=str(req.get('code',''))
                if not re.fullmatch(r'[0-9]{8,14}',code):raise ValueError('Código inválido')
                with db() as c:
                    row=c.execute('SELECT code,name,brand,size,source FROM reference_catalog WHERE code=?',(code,)).fetchone()
                if row:return self.reply(200,dict(zip(('code','name','brand','size','source'),row)))
                with LOOKUP_LOCK:
                    t=time.monotonic();LOOKUP_TIMES[:]=[x for x in LOOKUP_TIMES if t-x<60]
                    if len(LOOKUP_TIMES)>=12:return self.reply(429,{'error':'Límite temporal de consultas externas. Puedes completar manualmente.'})
                    LOOKUP_TIMES.append(t)
                try:
                    url='https://world.openfoodfacts.org/api/v2/product/'+code+'.json?fields=code,product_name_es,product_name,brands,quantity'
                    request=urllib.request.Request(url,headers={'User-Agent':'Enlace-Pilot/0.2 (Metamorfosis Lab; barcode lookup)'})
                    with urllib.request.urlopen(request,timeout=7) as r:a=json.load(r)
                    p=a.get('product',{});name=p.get('product_name_es') or p.get('product_name')
                    if not name:return self.reply(200,{})
                    result={'code':code,'name':str(name)[:200],'brand':str(p.get('brands') or '')[:120],'size':str(p.get('quantity') or '')[:120],'source':'Open Food Facts (ODbL)'}
                    with LOCK,db() as c:
                        c.execute('INSERT OR IGNORE INTO reference_catalog VALUES(?,?,?,?,?)',tuple(result.values()));c.commit()
                    return self.reply(200,result)
                except urllib.error.HTTPError as e:
                    if e.code==404:return self.reply(200,{})
                    return self.reply(503,{'error':'Catálogo externo no disponible. Puedes registrar manualmente.'})
                except Exception:return self.reply(503,{'error':'Catálogo externo no disponible. Puedes registrar manualmente.'})
            if self.path=='/api/state':
                req=json.loads(self.body(12*1024*1024));s=req['state']
                if not safe_state(s):raise ValueError('Datos inválidos')
                body=json.dumps(s,ensure_ascii=False,allow_nan=False)
                with LOCK,db() as c:
                    backup(c);c.execute('BEGIN IMMEDIATE');r,old=c.execute('SELECT rev,body FROM state WHERE id=1').fetchone()
                    if r!=req['revision']:return self.reply(409,{'error':'Otro dispositivo guardó cambios. Recarga antes de repetir la acción.'})
                    prev=json.loads(old);oldmoves=prev.get('movements',[]);moves=s.get('movements',[])
                    oldcredit=prev.get('credit',[]);credit=s.get('credit',[])
                    if not isinstance(credit,list) or credit[:len(oldcredit)]!=oldcredit or moves[:len(oldmoves)]!=oldmoves:raise ValueError('No se permite alterar movimientos históricos')
                    newmoves=moves[len(oldmoves):];newcredit=credit[len(oldcredit):]
                    if any(not isinstance(m,dict) for m in newmoves+newcredit):raise ValueError('Movimiento inválido')
                    oldprices={p['id']:p['price'] for p in prev.get('products',[])}
                    restricted=any(p['id'] in oldprices and p['price']!=oldprices[p['id']] for p in s['products']) or any(m.get('type') in ('hogar','local','merma','costo_admin') for m in newmoves) or any(m.get('type')=='policy' for m in newcredit)
                    if restricted:
                        key=self.client_address[0];t=time.monotonic();attempts=[x for x in PIN_TRIES.get(key,[]) if t-x<300]
                        if len(attempts)>=5:return self.reply(429,{'error':'Demasiados intentos de clave administrativa. Espera cinco minutos.'})
                        if not hmac.compare_digest(str(req.get('adminPin','')),ADMIN_PIN):
                            PIN_TRIES[key]=attempts+[t];return self.reply(403,{'error':'Clave administrativa incorrecta'})
                        PIN_TRIES.pop(key,None)
                    for m in newmoves:
                        if m.get('type')=='costo_admin' and (m.get('price')!=0 or m.get('cash')!=m.get('q',0)*m.get('cost',-1)):raise ValueError('Retiro al costo inconsistente')
                    balances={};allowed={}
                    for m in credit:
                        typ=m.get('type');cid=m.get('customer');amt=m.get('amount',0)
                        if not isinstance(cid,str) or not cid or not isinstance(amt,int) or amt<0 or typ not in ('charge','payment','policy'):raise ValueError('Registro de fiado inválido')
                        if typ=='policy':
                            if not isinstance(m.get('allowed'),bool):raise ValueError('Autorización inválida')
                            allowed[cid]=m['allowed']
                        if typ=='charge':
                            if not allowed.get(cid) or amt<=0:raise ValueError('Cliente no autorizado para fiado')
                            balances[cid]=balances.get(cid,0)+amt
                        if typ=='payment':
                            if amt<=0 or amt>balances.get(cid,0):raise ValueError('Abono superior al saldo')
                            balances[cid]-=amt
                    # Registra únicamente atributos técnicos de nuevos eventos, no texto comercial.
                    oldlog=json.loads(old).get('log',[]);newlog=s.get('log',[])
                    if newlog[:len(oldlog)]!=oldlog:raise ValueError('No se puede modificar historial registrado')
                    for e in newlog[len(oldlog):]:
                        meta={k:v for k,v in e.items() if k in ('type','reviewSeconds','captureSeconds','fieldsCorrected','differences','batchSize','method') and isinstance(v,(int,float,str))}
                        c.execute('INSERT INTO metrics(event,created,body) VALUES(?,?,?)',(str(e.get('action',''))[:60],datetime.datetime.now(datetime.timezone.utc).isoformat(),json.dumps(meta)))
                    c.execute('UPDATE state SET rev=?,body=? WHERE id=1',(r+1,body));c.commit()
                return self.reply(200,{'revision':r+1})
            if self.path in ('/api/upload','/extract'):
                data=self.body();name=Path(unquote(self.headers.get('X-Filename','documento'))).name[:180];ext=Path(name).suffix.lower();digest=hashlib.sha256(data).hexdigest()
                if ext not in ('.xml','.txt','.csv','.pdf','.png','.jpg','.jpeg','.webp','.bmp','.tif','.tiff'):raise ValueError('Formato no admitido')
                with LOCK,db() as c:
                    backup(c);c.execute('INSERT OR IGNORE INTO originals VALUES(?,?,?,?)',(digest,name,data,datetime.datetime.now(datetime.timezone.utc).isoformat()));c.commit()
                if self.path=='/api/upload':return self.reply(200,{'original':digest})
                try:t,m=extract(data,ext);return self.reply(200,{'original':digest,'text':t,'method':m,'warning':'' if t.strip() else 'Sin texto legible; ingresa los datos manualmente.'})
                except Exception:return self.reply(200,{'original':digest,'text':'','method':'manual','warning':'No se pudo extraer el texto. El original quedó guardado; completa los campos.'})
            self.reply(404,{'error':'Ruta desconocida'})
        except (ValueError,KeyError,TypeError) as e:self.reply(422,{'error':str(e)[:180]})
        except Exception:self.reply(500,{'error':'No se pudo guardar o procesar. Conserva el original y revisa el servidor.'})

def report():
    with db() as c:
        rows=c.execute('SELECT event,created,body FROM metrics ORDER BY id').fetchall()
    events={};times=[];corrections=0;batches=[]
    for event,created,body in rows:
        events[event]=events.get(event,0)+1;m=json.loads(body)
        if event=='documento' and isinstance(m.get('reviewSeconds'),(int,float)):times.append(m['reviewSeconds']);corrections+=m.get('fieldsCorrected',0)
        if event=='lote' and isinstance(m.get('captureSeconds'),(int,float)):batches.append(m['captureSeconds'])
    print(json.dumps({'eventos':events,'documentos_con_tiempo':len(times),'segundos_revision_total':sum(times),'campos_editados':corrections,'lotes_cerrados':len(batches),'segundos_lote_total':sum(batches),'desde':rows[0][1] if rows else None,'hasta':rows[-1][1] if rows else None,'nota':'Tiempos observados en interfaz, incluyen pausas; no equivalen a ahorro ni precisión validada.'},ensure_ascii=False,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('accion',nargs='?',choices=['serve','backup','report','rotate-credentials'],default='serve');p.add_argument('--port',type=int,default=8765);p.add_argument('--bind',default='127.0.0.1');p.add_argument('--cert');p.add_argument('--key');a=p.parse_args();DATA.mkdir(mode=0o700,parents=True,exist_ok=True)
    if a.accion=='backup':
        with db() as c: print(backup(c,True));raise SystemExit
    if a.accion=='report':report();raise SystemExit
    if a.accion=='rotate-credentials':rotate_credentials();raise SystemExit
    PASSWORD=os.environ.get('ENLACE_PASSWORD','')
    if not PASSWORD:
        f=DATA/'clave.txt'
        if not f.exists():f.write_text(secrets.token_urlsafe(18));os.chmod(f,0o600)
        PASSWORD=f.read_text().strip()
        print('Usuario: comercio | Clave:',PASSWORD,flush=True)
    if len(PASSWORD)<12:raise SystemExit('Clave de al menos 12 caracteres')
    ADMIN_PIN=os.environ.get('ENLACE_ADMIN_PIN','')
    if not ADMIN_PIN:
        f=DATA/'clave_admin.txt'
        if not f.exists():f.write_text(str(secrets.randbelow(90_000_000)+10_000_000));os.chmod(f,0o600)
        ADMIN_PIN=f.read_text().strip()
    if not re.fullmatch(r'[0-9]{6,12}',ADMIN_PIN):raise SystemExit('Clave administrativa: 6 a 12 dígitos')
    if not os.environ.get('ENLACE_ADMIN_PIN'):print('Clave administrativa (mantener privada):',ADMIN_PIN,flush=True)
    seed_catalog()
    with db() as c:backup(c)
    proxy=os.environ.get('ENLACE_PROXY_TLS')=='1'
    if proxy and (not os.environ.get('ENLACE_PASSWORD') or not os.environ.get('ENLACE_ADMIN_PIN')):raise SystemExit('El despliegue detrás de proxy exige secretos explícitos de entorno')
    if a.bind!='127.0.0.1' and not (a.cert and a.key) and not proxy:raise SystemExit('Acceso desde otros equipos exige HTTPS y certificado de confianza')
    srv=ThreadingHTTPServer((a.bind,a.port),Handler)
    scheme='http'
    if a.cert and a.key:
        import ssl
        ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER);ctx.minimum_version=ssl.TLSVersion.TLSv1_2;ctx.load_cert_chain(a.cert,a.key);srv.socket=ctx.wrap_socket(srv.socket,server_side=True);scheme='https'
    print(f'Enlace: {scheme}://{a.bind}:{a.port}',flush=True);srv.serve_forever()
