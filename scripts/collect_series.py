import os,re,json,html,subprocess,pathlib,collections,time,concurrent.futures as cf
from urllib.parse import urlparse,parse_qs
B='https://www.csfd.sk'; P={'netflix':('Netflix','netflix'),'hbo-max':('HBO Max','hbomax'),'sky-showtime':('SkyShowtime','skyshowtime')}
MAXP={'netflix':171,'hbo-max':52,'sky-showtime':31}
D=pathlib.Path(os.environ.get('CAT_CACHE','/tmp/cat-cache'))/'series';D.mkdir(parents=True,exist_ok=True)
VALID={'netflix':'www.netflix.com','hbo-max':'www.hbomax.com','sky-showtime':'www.skyshowtime.com'}
def get(u,k):
 p=D/k
 if p.exists():return p.read_text()
 for i in range(5):
  r=subprocess.run(['curl','-sSL','--max-time','20','-w','\n%{http_code}',u],capture_output=True)
  body,_,code=r.stdout.decode(errors='replace').rpartition('\n')
  if code=='200':p.write_text(body);time.sleep(0.3);return body
  time.sleep(5*2**i if code in('429','503','000') else 2)
 raise RuntimeError(f'{code} {u}')
def links(s,logo):return [html.unescape(u) for u in re.findall(r'href="([^"]+)"[^>]*\bvod-logo-'+logo+r'\b',s)]
def direct(u):return parse_qs(urlparse(u).query).get('sub_id5',[u])[0]
def catalog(arg):
 p,n=arg; u=f'{B}/vod/{p}/?'+(f'page={n}&' if n>1 else '')+'sort=rating&films=0&others=0';s=get(u,f'{p}-{n}'); out=[]
 for a in re.findall(r'<article[^>]*updated-article-play[^>]*>(.*?)</article>',s,re.S):
  m=re.search(r'<a href="(/film/[^"]+/prehlad/)" class="film-title-name">([^<]+)</a>',a)
  if not m:continue
  ls=links(a,P[p][1]); posters=re.findall(r'//image\.pmgstatic\.com/[^"\s,]+/film/posters/[^"\s,]+',a.split('</figure>')[0])
  if ls:out.append((p,n,u,m[1],ls[0],'https:'+posters[-1] if posters else None))
 return out
def page(path):return get(B+path,path.strip('/').replace('/','_'))
def ld(s):
 j=re.search(r'<script type="application/ld\+json">(.*?)</script>',s,re.S)
 try:return json.loads(j[1]) if j else {}
 except Exception:return {}
def series(row):
 p,n,ev,path,link,lposter=row
 parts=path.strip('/').split('/')  # film, id, [season], prehlad
 parent='/'+'/'.join(parts[:2])+'/prehlad/'
 try:s=page(parent); ss=page(path) if parent!=path else s
 except Exception:return p,n,'fetch_failed',None
 d=ld(s); r=re.search(r'class="film-rating-average">\s*(\d+)%',s); rating=int(r[1]) if r else None
 if d.get('@type')!='TVSeries':return p,n,'not_series',None
 if rating is None:return p,n,'unrated',None
 if rating<75:return p,n,'below',None
 t=html.unescape(d.get('name') or '') or None
 y=re.search(r'class="origin">.*?(\d{4})',s,re.S); y=int(y[1]) if y else None
 g=re.search(r'class="genres">(.*?)</div>',s,re.S); g=[html.unescape(x.strip()) for x in re.split(r'\s*/\s*|\s{2,}',html.unescape(re.sub(r'<[^>]+>','',g[1])).replace('\xa0',' ')) if x.strip()] if g else []
 targets={direct(v) for v in links(s,P[p][1])+links(ss,P[p][1])}; url=direct(link)
 poster=d.get('image')
 if not isinstance(poster,str) or not poster.startswith('https://image.pmgstatic.com/') or '/film/posters/' not in poster:
  pm=re.findall(r'//image\.pmgstatic\.com/[^"\s,]+/film/posters/[^"\s,]+',s.split('film-posters')[1][:3000]) if 'film-posters' in s else []
  poster='https:'+pm[-1] if pm else lposter
 ok=urlparse(url).hostname==VALID[p] and url in targets
 return p,n,'ok',dict(title=t,year=y,rating=rating,type='series',genres=g,platform=P[p][0],csfd=B+parent,url=url if ok else None,poster=poster,regional_evidence=ev,_direct=parent==path)
if __name__=='__main__':
 outpath=pathlib.Path(os.environ['CAT_SERIES_OUT']); found={}; stat=collections.Counter()
 with cf.ThreadPoolExecutor(4) as ex:
  for p in P:
   n=1
   while n<=MAXP[p]:
    rows=[]
    for k in range(n,min(MAXP[p],n+2)+1):
     try:rows+=catalog((p,k))
     except Exception as e:print('CATFAIL',p,k,e,flush=True)
    c=collections.Counter()
    for _,_,k,x in ex.map(series,rows):
     c[k]+=1
     if x:
      key=(x['platform'],x['csfd']); o=found.get(key)
      if not o or (x['url'] and not o['url']) or (x['_direct'] and not o['_direct'] and (x['url'] or not o['url'])):found[key]=x
    stat.update(c); print(p,n,dict(c),flush=True)
    if rows and c['ok']==0 and c['below']>=len(rows)*0.8:break
    n+=3
 res=sorted(({k:v for k,v in x.items() if k!='_direct'} for x in found.values()),key=lambda x:(-x['rating'],(x['title'] or '').casefold(),x['platform']))
 outpath.write_text(json.dumps(res,ensure_ascii=False,indent=2)+'\n')
 print('STAT',dict(stat)); print('TOTAL',collections.Counter(x['platform'] for x in res),'nullurl',sum(x['url'] is None for x in res),'nullposter',sum(x['poster'] is None for x in res))
