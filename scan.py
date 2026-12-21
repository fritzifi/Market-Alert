import json, os, re, urllib.request, pathlib, time, datetime
P=pathlib.Path('site'); P.mkdir(exist_ok=True)
companies={'Aeva (AEVA)':'0001789029','indie Semiconductor (INDI)':'0001841925','Ouster (OUST)':'0001816581','Kopin (KOPN)':'0000771266'}
contact=os.environ.get('SEC_CONTACT',''); topic=os.environ.get('NTFY_TOPIC','')
if '@' not in contact: raise SystemExit('SEC_CONTACT secret missing')
old=json.loads((P/'data.json').read_text()) if (P/'data.json').exists() else {'items':[],'seen':[],'initialized':[]}
seen=set(old['seen']); initialized=set(old['initialized']); items=old['items']; errors=[]; fresh=[]
for name,cik in companies.items():
 try:
  req=urllib.request.Request('https://data.sec.gov/submissions/CIK'+cik+'.json',headers={'User-Agent':'MarketAlert/1.0 '+contact,'Accept':'application/json'})
  with urllib.request.urlopen(req,timeout=30) as r: d=json.load(r)['filings']['recent']
  for i,form in enumerate(d['form']):
   if form!='8-K': continue
   def f(k): return d.get(k,['']*len(d['form']))[i]
   codes=set(re.findall(r'\b\d\.\d\d\b',f('items')))
   if not codes & {'1.01','2.01'}: continue
   acc=f('accessionNumber'); doc=f('primaryDocument')
   if not re.fullmatch(r'\d{10}-\d{2}-\d{6}',acc) or not re.fullmatch(r'[A-Za-z0-9_.-]+',doc): continue
   if acc in seen: continue
   item={'id':acc,'company':name,'date':f('filingDate'),'type':' / '.join(sorted(codes & {'1.01','2.01'})),'url':'https://www.sec.gov/Archives/edgar/data/'+str(int(cik))+'/'+acc.replace('-','')+'/'+doc}
   seen.add(acc); items.append(item)
   if name in initialized: fresh.append(item)
  initialized.add(name)
 except Exception as e: errors.append(name+': '+str(e))
 time.sleep(0.3)
# Notification failures fail the job before state is committed, so retry on next run.
if topic:
 if not re.fullmatch(r'[A-Za-z0-9_-]{20,100}',topic): raise SystemExit('NTFY_TOPIC must be 20-100 random URL-safe characters')
 for x in fresh:
  req=urllib.request.Request('https://ntfy.sh/'+topic,data=(x['company']+' SEC 8-K '+x['type']+'\n'+x['url']).encode(),headers={'Title':'Market Alert - SEC filing'},method='POST')
  with urllib.request.urlopen(req,timeout=30) as r: r.read()
items.sort(key=lambda x:x['date'],reverse=True)
(P/'data.json').write_text(json.dumps({'items':items[:200],'seen':sorted(seen),'initialized':sorted(initialized),'errors':errors,'checked':datetime.datetime.now(datetime.timezone.utc).isoformat(),'notifications':bool(topic)},ensure_ascii=False))
