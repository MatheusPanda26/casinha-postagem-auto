"""Uso: python3 postar.py <nome na fila> <capa em ms> <link publico do video>. Publica UM reel e registra em postados.tsv."""
import json, os, subprocess, sys, time, urllib.request, urllib.error, urllib.parse
B=os.path.dirname(os.path.abspath(__file__)); IG="17841464337741110"; V="v27.0"
T=subprocess.run(["security","find-generic-password","-a","casinhanoesquema","-s","postador-casinha-instagram","-w"],capture_output=True,text=True).stdout.strip()
LOG=f"{B}/postados.tsv"
def req(url, data=None, headers=None, t=60):
    h={"Authorization":"Bearer "+T}; h.update(headers or {})
    if isinstance(data,dict): data=urllib.parse.urlencode(data).encode()
    try: return json.load(urllib.request.urlopen(urllib.request.Request(url,data=data,headers=h),timeout=t))
    except urllib.error.HTTPError as e: sys.exit(f"ERRO {e.code}: "+e.read().decode()[:900].replace(T,"***"))
nome,capa,link=sys.argv[1:4]
if os.path.exists(LOG) and any(l.split("\t")[1]==nome for l in open(LOG) if "\t" in l): sys.exit("JA CONSTA em postados.tsv, nao vou repetir")
G=f"https://graph.facebook.com/{V}"
leg=open(f"{B}/fila/{nome}.txt").read().strip()
c=req(f"{G}/{IG}/media",{"video_url":link,"media_type":"REELS","caption":leg,"share_to_feed":"true","thumb_offset":capa,"is_ai_generated":"true"})
print("conteiner",c["id"],flush=True)
for _ in range(40):
    s=req(f"{G}/{c['id']}?fields=status_code,status"); print(s.get("status_code"),flush=True)
    if s["status_code"]=="FINISHED": break
    if s["status_code"] in("ERROR","EXPIRED"): sys.exit(str(s))
    time.sleep(15)
else: sys.exit("ainda processando; nada foi publicado")
# registra a tentativa antes, para nunca publicar em dobro se a resposta se perder
with open(LOG,"a") as f: f.write(f"{time.strftime('%F %T')}\t{nome}\tPUBLICANDO\t{c['id']}\n")
m=req(f"{G}/{IG}/media_publish",{"creation_id":c["id"]},t=120)
with open(LOG,"a") as f: f.write(f"{time.strftime('%F %T')}\t{nome}\tPUBLICADO\t{m['id']}\n")
print("PUBLICADO",m["id"]); print(req(f"{G}/{m['id']}?fields=permalink,media_type,timestamp"))
