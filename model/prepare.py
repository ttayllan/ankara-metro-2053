"""Builds data/cells.csv and data/workplaces.csv from data/raw (only needed if the raw data changes). Needs shapely.

Neighbourhood counts are spread over mapped homes inside each boundary, on a 200 m grid: data/raw/osm_homes.csv.gz has one row for each building,
with blocks of flats weighing 2, houses 0.3, other buildings 1 and mapped floors 0.35 each. Where buildings are missing, residential streets stand in
for them, and where streets are missing too, the first model's density map or residential land.
"""
import json,glob,sys,re,unicodedata,math,collections,csv
import numpy as np, shapely
from shapely.geometry import Polygon,LineString,MultiPolygon,Point
from shapely.ops import polygonize,unary_union
from shapely.strtree import STRtree
import gzip,os
HERE=os.path.dirname(os.path.abspath(__file__))
g=lambda k: json.load(gzip.open(f"{HERE}/data/raw/{k}.json.gz"))["elements"]
LAT0,LON0=39.93,32.85; KX=111.32*math.cos(math.radians(LAT0)); KY=111.0
xy=lambda la,lo:((lo-LON0)*KX,(la-LAT0)*KY)
def norm(s):
    s=s.replace("İ","i").replace("I","ı").lower().replace("ı","i"); s="".join(c for c in unicodedata.normalize("NFKD",s) if not unicodedata.combining(c))
    s=re.sub(r"\b(mahallesi|mah|mh|koyu)\b\.?","",s); return re.sub(r"[^a-z0-9]","",s)
def relpoly(r):
    ls=[LineString([xy(p["lat"],p["lon"]) for p in m["geometry"] if p]) for m in r["members"] if m["type"]=="way" and m.get("role")!="inner" and len(m.get("geometry") or [])>1]
    P=list(polygonize(unary_union(ls))); return unary_union(P) if P else None
adm=g("osm_boundaries"); dist={}; mah=[]
for r in adm:
    p=relpoly(r)
    if p is None or p.is_empty: continue
    if r["tags"]["admin_level"]=="6": dist[norm(r["tags"]["name"])]=p
    else: mah.append((norm(r["tags"]["name"]),r["tags"]["name"],p))
print("districts",len(dist),"mahalle",len(mah))
pop=[(r["district"],r["neighbourhood"],int(r["residents_2025"])) for r in csv.DictReader(open(f"{HERE}/data/raw/neighbourhoods_2025.csv",encoding="utf-8"))]
# assign each boundary to a district
idx=collections.defaultdict(list)
for k,nm,p in mah:
    c=p.representative_point(); d=max(dist,key=lambda q:(dist[q].intersection(p).area))
    if dist[d].intersection(p).area>0: idx[d,k].append(p)
OUT=[];miss=[]
import difflib
for d,m,n in pop:
    dk,k=norm(d),norm(m); q=idx.get((dk,k))
    if not q:
        c=difflib.get_close_matches(k,[b for a,b in idx if a==dk],1,.85); q=idx.get((dk,c[0])) if c else None
    if q: OUT.append((d,m,n,unary_union(q)))
    else: miss.append((d,m,n))
print("matched",len(OUT),sum(o[2] for o in OUT),"missed",len(miss),sum(x[2] for x in miss)); print(sorted(miss,key=lambda x:-x[2])[:40])
lu=g("osm_landuse"); res=[];non=[]
for w in lu:
    G=w.get("geometry") or []
    if len(G)<4: continue
    p=Polygon([xy(q["lat"],q["lon"]) for q in G]).buffer(0)
    (res if w["tags"]["landuse"]=="residential" else non if w["tags"]["landuse"] in("industrial","military") else []).append(p)
print("res km2",sum(p.area for p in res),"nonres",sum(p.area for p in non))
S=.1; C=.2
rt=STRtree(res); nt=STRtree(non)
cells=collections.defaultdict(float); full=0; byclass=0
_d=np.array([[float(z) for z in r] for r in list(csv.reader(gzip.open(f"{HERE}/data/raw/density_classes.csv.gz","rt")))[1:]])
CLASS={1:160,2:541,3:1195,4:2409}      # residents per 200 m cell, fitted to the station directory of the first model
dx,dy=(_d[:,1]-LON0)*KX,(_d[:,0]-LAT0)*KY; dv=np.array([CLASS[int(c)] for c in _d[:,2]],float); dt=STRtree(shapely.points(dx,dy))
_p=lambda f: np.array([[float(z) for z in r] for r in list(csv.reader(gzip.open(f"{HERE}/data/raw/{f}.csv.gz","rt")))[1:]])
def points(f): v=_p(f); q=np.c_[(v[:,1]-LON0)*KX,(v[:,0]-LAT0)*KY]; return q,v[:,2],STRtree(shapely.points(q))
HOMES,STREETS=points("osm_homes"),points("osm_streets"); how=collections.Counter()
def spread(d,n,q,w):
    u,h=np.unique(np.floor(q/C).astype(int),axis=0,return_inverse=True)
    for a,z in zip(u,np.bincount(h.ravel(),w/w.sum()*n)): cells[d,round(a[0]*C+C/2,3),round(a[1]*C+C/2,3)]+=z
for d,m,n,P in OUT:
    i,j=(x[2].query(P,predicate="contains") for x in (HOMES,STREETS)); km=STREETS[1][j].sum()
    if len(i)>=5 and n/len(i)<=150: spread(d,n,HOMES[0][i],HOMES[1][i]); how["buildings"]+=n; continue
    if km>.3 and n/km<=4000: spread(d,n,STREETS[0][j],STREETS[1][j]); how["streets"]+=n; continue
    how["land"]+=n
    x0,y0,x1,y1=P.bounds
    gx,gy=np.meshgrid(np.arange(math.floor(x0/S)*S+S/2,x1,S),np.arange(math.floor(y0/S)*S+S/2,y1,S)); pts=shapely.points(gx.ravel(),gy.ravel())
    pts=pts[shapely.contains(P,pts)]
    if len(pts)==0: pts=np.array([P.representative_point()])
    r=np.zeros(len(pts),bool); r[rt.query(pts,predicate="within")[0]]=True
    q=np.zeros(len(pts),bool); q[nt.query(pts,predicate="within")[0]]=True
    a=r&~q; ar=a.sum()*S*S
    if ar<.02 or n/max(ar,1e-6)>70000:      # little or no mapped housing: use everything except industry and barracks
        a=~q if (~q).any() else np.ones(len(pts),bool); full+=n
    # inside the first model's density map, its four classes say where in the neighbourhood people live
    j=dt.query(P,predicate="contains"); v=dv[j]
    if v.sum()*1.0>=.35*n and len(j)>=3:
        for q,k in zip(j,v): cells[d,round(float(dx[q]),3),round(float(dy[q]),3)]+=n*k/v.sum()
        byclass+=n; continue
    w=n/a.sum()
    for p in pts[a]: cells[d,round(math.floor(p.x/C)*C+C/2,3),round(math.floor(p.y/C)*C+C/2,3)]+=w
manual={"Yukarı Dikmen":(39.878,32.838),"Akıncı":(40.085,32.565),"Esenboğa Merkez":(40.165,32.975),"Arka Topraklık":(39.921,32.876),"Oğulbey":(39.70,32.80),"Karaoğlan":(39.745,32.815),"Lalabel":(39.945,33.09),"Saray":(40.06,32.62)}
for d,m,n in miss:
    if m in manual and d!="Polatlı":
        x,y=xy(*manual[m]); cells[d,round(math.floor(x/C)*C+C/2,3),round(math.floor(y/C)*C+C/2,3)]+=n
print(dict(how)); print("cells",len(cells),"people",round(sum(cells.values())),"spread by density class",round(byclass),"spread over whole area",full)
with open(f"{HERE}/data/cells.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["district","lat","lon","residents_2025"])
    for (d,x,y),v in sorted(cells.items()): w.writerow([d,round(LAT0+y/KY,5),round(LON0+x/KX,5),round(v,1)])
el=g("osm_workplaces")
W=dict(bank=2,hospital=6,school=1.5,clinic=2,pharmacy=.8,restaurant=1.2,cafe=1.2,townhall=8,courthouse=10); gc=collections.Counter()
for x in el:
    t=x["tags"]; a=t.get("amenity"); 
    if a in("university","college"): continue
    w=W.get(a) or (3 if "office" in t else 1 if "shop" in t else 0)
    la=x.get("lat") or x["center"]["lat"]; lo=x.get("lon") or x["center"]["lon"]; X,Y=xy(la,lo); gc[round(math.floor(X/C)*C+C/2,3),round(math.floor(Y/C)*C+C/2,3)]+=w
with open(f"{HERE}/data/workplaces.csv","w",newline="") as f:
    w=csv.writer(f); w.writerow(["lat","lon","weight"])
    for (x,y),v in sorted(gc.items()): w.writerow([round(LAT0+y/KY,5),round(LON0+x/KX,5),round(v,2)])
print("workplace cells",len(gc),sum(gc.values()))
