"""Amplía el catálogo abierto sin sobrescribir referencias ya verificadas.
Open Food Facts, ODbL 1.0. No contiene precios ni información del comercio.
"""
import argparse,csv,json,time,urllib.parse,urllib.request,os,tempfile
from pathlib import Path
FIELDS=['codigo','nombre','marca','formato','fuente']
p=argparse.ArgumentParser();p.add_argument('--paginas',type=int,default=3,choices=range(1,11));p.add_argument('--desde',type=int,default=1);p.add_argument('--salida',default=str(Path(__file__).with_name('catalogo_chile.csv')));a=p.parse_args()
if a.desde<1:raise SystemExit('--desde debe ser >= 1')
out=Path(a.salida);rows={}
if out.exists():
    with out.open(encoding='utf-8-sig',newline='') as f:
        for x in csv.DictReader(f): rows[x['codigo']]=[x.get(k,'') for k in FIELDS]
initial=len(rows);success=0
for page in range(a.desde,a.desde+a.paginas):
    q=urllib.parse.urlencode({'countries_tags':'en:chile','page_size':100,'page':page,'fields':'code,product_name_es,product_name,brands,quantity'})
    req=urllib.request.Request('https://world.openfoodfacts.org/api/v2/search?'+q,headers={'User-Agent':'Enlace-Pilot/0.3 (Metamorfosis Lab; local catalog)'})
    try:
        with urllib.request.urlopen(req,timeout=25) as r:data=json.load(r)
    except Exception as e:
        print('Consulta interrumpida:',e);break
    success+=1;products=data.get('products',[])
    for x in products:
        code=str(x.get('code',''));name=x.get('product_name_es') or x.get('product_name')
        if code.isascii() and code.isdigit() and 8<=len(code)<=14 and name:
            rows.setdefault(code,[code,name,x.get('brands') or '',x.get('quantity') or '','Open Food Facts (ODbL)'])
    print('Página',page,'| referencias:',len(rows),flush=True)
    if not products:break
    if page<a.desde+a.paginas-1:time.sleep(7)
if not success:raise SystemExit('No se pudo actualizar. El catálogo anterior permanece intacto.')
if not rows:raise SystemExit('Sin referencias; no se generó archivo.')
out.parent.mkdir(parents=True,exist_ok=True)
with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8-sig',newline='',dir=out.parent,delete=False) as f:
    temp=f.name;w=csv.writer(f);w.writerow(FIELDS);w.writerows(rows.values())
os.replace(temp,out)
print('Archivo:',out.resolve(),'| Nuevas:',len(rows)-initial,'| Total:',len(rows),'| Reinicia Enlace para incorporarlas. Fuente: Open Food Facts, ODbL 1.0.')
