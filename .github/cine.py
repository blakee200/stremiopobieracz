import json,re,urllib.parse
from http.server import *
B="http://127.0.0.1:9911"
def ep(s,e,d="2020-01-01"):return {"id":f"x:{s}:{e}","season":s,"episode":e,"name":f"Rozdział {e}","released":d+"T00:00:00Z"}
M={"tt1375666":("movie","Inception","2010","A thief who steals corporate secrets through the use of dream-sharing technology is given the inverse task of planting an idea.",["Action","Sci-Fi"],"8.8"),
"tt0062622":("movie","2001: A Space Odyssey","1968","After uncovering a mysterious artifact, a spacecraft is sent to Jupiter.",["Adventure","Sci-Fi"],"8.3"),
"tt0245429":("movie","Spirited Away","2001","A girl wanders into a world ruled by gods.",["Animation"],"8.6"),
"tt5753856":("series","Dark","2017-2020","A family saga with a supernatural twist, set in a German town.",["Crime","Drama","Mystery"],"8.7"),
"tt9999999":("movie","Holiday","1938","x",[],"7"),"tt9999998":("movie","Holiday","2018","x",[],"6")}
class H(BaseHTTPRequestHandler):
  def log_message(s,*a):None
  def do_GET(s):
    p=urllib.parse.unquote(s.path);ct="application/json"
    if m:=re.match(r"/meta/(\w+)/(tt\d+)\.json",p):
      k,n,y,d,g,r=M[m[2]];o={"meta":{"id":m[2],"name":n,"releaseInfo":y,"description":d,"genres":g,"imdbRating":r,"cast":["Aktor Pierwszy","Aktorka Druga"],"director":["Reżyser"],"runtime":"148 min","poster":f"{B}/p/{m[2]}.svg","background":f"{B}/p/{m[2]}.svg","videos":[ep(a,b) for a in(1,2,3) for b in range(1,6)]+[ep(3,6,"2099-01-01")] if k=="series" else []}}
    elif m:=re.match(r"/catalog/(\w+)/top/search=(.*)\.json",p):
      o={"metas":[{"id":i,"name":v[1],"releaseInfo":v[2]} for i,v in M.items() if v[0]==m[1] and m[2].lower().replace(":","") in v[1].lower().replace(":","")]}
    elif p.startswith("/p/"):
      i=p[3:-4];h=int(i[2:])%360;ct="image/svg+xml";b=f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 300" width="200" height="300"><rect width="200" height="300" fill="hsl({h},50%,30%)"/><circle cx="100" cy="120" r="60" fill="hsl({h},60%,55%)"/></svg>'.encode()
    else:o={}
    if ct[0]=="a":b=json.dumps(o).encode()
    s.send_response(200);s.send_header("Content-Type",ct);s.end_headers();s.wfile.write(b)
ThreadingHTTPServer(("127.0.0.1",9911),H).serve_forever()
