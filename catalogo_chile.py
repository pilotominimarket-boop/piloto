"""Descarga explícita y acotada de referencias de Open Food Facts disponibles en Chile.
No contiene precios, costos, existencias ni datos del comercio. No garantiza cobertura.
"""
import argparse,csv,json,time,urllib.parse,urllib.request
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--paginas',type=int,default=3,choices=range(1,11));p.add_argument('--salida',default='catalogo_chile.csv');a=p.parse_args()
rows={};failed=False
for page in range(1,a.paginas+1):
    q=urllib.parse.urlencode({'countries_tags':'en:chile','page_size':100,'page':page,'fields':'code,product_name_es,product_name,brands,quantity'})
    req=urllib.request.Request('https://world.openfoodfacts.org/api/v2/search?'+q,headers={'User-Agent':'Enlace-Pilot/0.2 (Metamorfosis Lab; initial catalog)'})
    try:
        with urllib.request.urlopen(req,timeout=30) as r:data=json.load(r)
    except Exception as e:
        print('Descarga interrumpida:',e);failed=True;break
    products=data.get('products',[])
    for x in products:
        code=str(x.get('code',''));name=x.get('product_name_es') or x.get('product_name')
        if code.isdigit() and 8<=len(code)<=14 and name:
            rows[code]=[code,name,x.get('brands',''),x.get('quantity',''),'Open Food Facts (ODbL)']
    print('Página',page,'| referencias únicas:',len(rows),flush=True)
    if not products:break
    if page<a.paginas:time.sleep(7)
if not rows:raise SystemExit('No se descargaron referencias; no se generó archivo.')
out=Path(a.salida)
if out.exists():raise SystemExit('El archivo ya existe. Usa --salida con otro nombre para evitar sobrescribirlo.')
with out.open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['codigo','nombre','marca','formato','fuente']);w.writerows(rows.values())
print('Archivo:',out.resolve(),'|',len(rows),'referencias; verifica identidad física. Fuente: Open Food Facts, ODbL 1.0. Descarga parcial:',failed)
