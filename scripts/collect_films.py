import os,re,json,html,subprocess,pathlib,collections,concurrent.futures as cf
from urllib.parse import urlparse,parse_qs
B='https://www.csfd.sk'; P={'netflix':('Netflix','netflix'),'hbo-max':('HBO Max','hbomax'),'sky-showtime':('SkyShowtime','skyshowtime')}
D=pathlib.Path(os.environ.get('CAT_CACHE','/tmp/cat-cache'))/'films';D.mkdir(parents=True,exist_ok=True)
def get(u,k):
 p=D/k
 if p.exists():return p.read_text()
 s=subprocess.check_output(['curl','-fsSL','--retry','1','--max-time','12',u],stderr=subprocess.DEVNULL).decode();p.write_text(s);return s
def links(s,logo):return [html.unescape(u) for u in re.findall(r'href="([^"]+)"[^>]*\bvod-logo-'+logo+r'\b',s)]
def direct(u):return parse_qs(urlparse(u).query).get('sub_id5',[u])[0]
def catalog(arg):
 p,n=arg; u=f'{B}/vod/{p}/?'+(f'page={n}&' if n>1 else '')+'sort=rating&series=0&others=0';s=get(u,f'{p}-{n}'); out=[]
 for a in re.findall(r'<article[^>]*updated-article-play[^>]*>(.*?)</article>',s,re.S):
  m=re.search(r'<a href="(/film/[^\"]+/prehlad/)" class="film-title-name">([^<]+)</a><span class="film-title-info">(.*?)</h3>',a,re.S)
  if not m:continue
  y=re.fullmatch(r'<span class="bullet"></span><span class="info">(\d{4})</span></span>',m[3]);g=re.search(r'film-origins-genres">.*?<span class="bullet"></span>([^<]+)',a,re.S); ls=links(a,P[p][1]);
  posters=re.findall(r'//image\.pmgstatic\.com/[^"\s,]+/film/posters/[^"\s,]+',a.split('</figure>')[0]);
  if y and ls:out.append((p,n,u,m[1],int(y[1]),html.unescape(m[2]),html.unescape(g[1]).split(', ') if g else [],ls[0],'https:'+posters[-1] if posters else None))
 return out
def film(row):
 p,n,ev,path,y,t,g,link,listing_poster=row
 try:s=get(B+path,path.split('/')[2])
 except Exception:return p,n,'fetch_failed',None
 r=re.search(r'class="film-rating-average">\s*(\d+)%',s); j=re.search(r'<script type="application/ld\+json">(.*?)</script>',s,re.S); d=json.loads(j[1]) if j else {}; rating=int(r[1]) if r else None
 if d.get('@type')!='Movie' or rating is None:return p,n,'not_movie_or_unrated',None
 if rating<75:return p,n,'below',None
 targets={direct(v) for v in links(s,P[p][1])}; url=direct(link)
 poster=d.get('image');
 if not isinstance(poster,str) or not poster.startswith('https://image.pmgstatic.com/') or '/film/posters/' not in poster:poster=listing_poster
 if not poster:return p,n,'no_poster',None
 domain=urlparse(url).hostname; valid={'netflix':'www.netflix.com','hbo-max':'www.hbomax.com','sky-showtime':'www.skyshowtime.com'}
 return p,n,'ok',dict(title=t,year=y,rating=rating,type='film',genres=g,platform=P[p][0],csfd=B+path,url=url if domain==valid[p] and url in targets else None,poster=poster,regional_evidence=ev)
def cat(arg):
 try:return arg,catalog(arg)
 except Exception as e:print('CATFAIL',arg,e,flush=True);return arg,[]
if __name__=='__main__':
 import sys
 start,end=map(int,sys.argv[1:]); outpath=pathlib.Path(os.environ['CAT_FILMS_OUT']); prior=[]; found={ (x['platform'],x['csfd']):x for x in prior}; stat=collections.defaultdict(collections.Counter)
 with cf.ThreadPoolExecutor(12) as ex:
  for i in range(start,end+1,3):
   cs=list(ex.map(cat,[(p,n) for p in P for n in range(i,min(end+1,i+3)) if n<=({'sky-showtime':12,'hbo-max':20}.get(p,end))]));
   for p,n,k,x in ex.map(film,[r for _,rs in cs for r in rs]):
    stat[p,n][k]+=1
    if x:found[x['platform'],x['csfd']]=x
   for arg,rs in cs:print(arg,len(rs),dict(stat[arg]),flush=True)
   result=sorted(found.values(),key=lambda x:(-x['rating'],x['title'].casefold(),x['platform'])); tmp=outpath.with_suffix('.tmp');tmp.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');tmp.replace(outpath); print('TOTAL',collections.Counter(x['platform'] for x in result),flush=True)
