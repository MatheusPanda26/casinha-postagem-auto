"""Roda no GitHub Actions (nuvem), mesmo com o Mac desligado. Publica o proximo da fila.tsv.
Normal: 8h/11h/14h/17h (Brasilia), 1h45 entre posts. Com --teste-reel: o proximo da fila-teste.tsv como REEL DE TESTE
(so para quem nao segue; o Instagram libera para os seguidores se for bem) as 9h30/12h30/15h30/18h30. agenda-AAAA-MM-DD.txt, PAUSADO,
veto pelo Drive (video fora da pasta 11. INSTA nao sai), confere o sha256 do download (hashes.tsv).
O Mac (sincronizar.sh) manda videos novos para a fila e move os postados para POSTADOS no Drive."""
import json,os,sys,time,subprocess,hashlib,datetime as dt,urllib.request,urllib.parse,urllib.error
from zoneinfo import ZoneInfo
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T=os.environ.get("IG_TOKEN","").strip() or sys.exit("falta o segredo IG_TOKEN")
IG="17841464337741110"; G="https://graph.facebook.com/v27.0"; HORAS=(8,11,14,17)
TR="--teste-reel" in sys.argv; HT=[(9,30),(12,30),(15,30),(18,30)]
eh_teste=lambda n:n.endswith("-T")
PASTA="1FQUNE_gkBwOyPySKGR5hwW-bn822OHfb"; POSTADOS="1iRPGHepBXLXufZ0lvaJt4OnFe4ceO8oG"
LOG=f"{B}/postados.tsv"; JA="--ja" in sys.argv
def agora(): return dt.datetime.now(ZoneInfo("America/Sao_Paulo")).replace(tzinfo=None,microsecond=0)
def ler(p): return [l.rstrip("\n").split("\t") for l in open(p) if l.strip() and not l.startswith("#")] if os.path.exists(p) else []
def git(*a): return subprocess.run(["git","-C",B,*a],capture_output=True,text=True)
def salvar(msg):
    if os.environ.get("TESTE"): return print("(teste) salvaria:",msg)
    """grava postados.tsv no repositorio na hora (antes de publicar, para nunca postar em dobro)"""
    git("add","postados.tsv"); git("commit","-qm",msg)
    for _ in range(5):
        if git("push","-q").returncode==0: return
        git("pull","-q","--rebase"); time.sleep(5)
    sys.exit("NAO consegui salvar postados.tsv no GitHub")
def anota(nome,st,id_):
    open(LOG,"a").write(f"{agora():%F %T}\t{nome}\t{st}\t{id_}\n"); salvar(f"{st} {nome}")
def req(url,data=None,t=60):
    if isinstance(data,dict): data=urllib.parse.urlencode(data).encode()
    r=urllib.request.Request(url,data=data,headers={"Authorization":"Bearer "+T})
    try: return json.load(urllib.request.urlopen(r,timeout=t))
    except urllib.error.HTTPError as e: sys.exit(f"ERRO {e.code}: "+e.read().decode()[:900].replace(T,"***"))
git("config","user.name","postador-casinha"); git("config","user.email","postador@users.noreply.github.com")
if os.path.exists(f"{B}/PAUSADO"): sys.exit(print("Postagem pausada (arquivo PAUSADO)"))
if TR and os.path.exists(f"{B}/TESTE-PAUSADO"): sys.exit(print("Reels de teste pausados (arquivo TESTE-PAUSADO): a conta ainda nao tem seguidores suficientes"))
log=ler(LOG); fila=ler(f"{B}/fila-teste.tsv" if TR else f"{B}/fila.tsv")
# 1) publicacao que ficou pela metade: pergunta ao Instagram
ultimo={l[1]:l for l in log}
for nome,l in ultimo.items():
    if l[2]!="PUBLICANDO": continue
    st=req(f"{G}/{l[3]}?fields=status_code").get("status_code"); print("conferindo",nome,st)
    if st=="PUBLISHED": anota(nome,"PUBLICADO",l[3])
    elif st in("FINISHED","ERROR","EXPIRED"):
        log.remove(l); open(LOG,"w").write("".join("\t".join(x)+"\n" for x in log)); salvar(f"volta para a fila {nome}")
    else: sys.exit(print("ainda publicando, espero a proxima rodada"))
log=ler(LOG); feitos={l[1] for l in log}; pend=[x for x in fila if x[0] not in feitos]
# 2) horario
ult=max((dt.datetime.fromisoformat(l[0]) for l in log if l[2]=="PUBLICADO" and eh_teste(l[1])==TR),default=dt.datetime(2000,1,1)); now=agora()
ag=f"{B}/agenda-{now:%F}.txt"; esp=os.path.exists(ag) and not TR
H=[tuple(map(int,x.split(":"))) for x in open(ag).read().split()] if esp else (HT if TR else [(h,0) for h in HORAS])
MIN=60 if esp else 105
if not JA and now-ult<dt.timedelta(minutes=MIN): sys.exit(print(f"ultimo post foi ha menos de {MIN} min, pulando"))
slot=ult+dt.timedelta(seconds=1) if JA else max((now.replace(hour=h,minute=m,second=0) for h,m in H if (h,m)<=(now.hour,now.minute)),default=None)
if slot is None or ult>=slot: sys.exit(print("o post deste horario ja saiu (ou ainda nao e hora), pulando"))
if not pend and TR: sys.exit(print("Fila de reels de teste vazia"))
if not pend: sys.exit("Fila vazia: nenhum video liberado. Ligue o Mac para produzir mais.")
# 3) veto pelo Drive (lista publica da pasta)
h=subprocess.run(["curl","-sL","--max-time","60",f"https://drive.google.com/embeddedfolderview?id={PASTA}"],capture_output=True,text=True).stdout
if POSTADOS not in h: sys.exit("NAO postei: nao consegui ler a pasta do Drive")
while pend and pend[0][2] not in h: print("vetado (saiu da pasta do Drive):",pend[0][0]); anota(pend[0][0],"VETADO","-"); pend.pop(0)
if not pend: sys.exit("Fila vazia depois dos vetos")
nome,capa,did=pend[0][:3]; leg=open(f"{B}/fila/{nome}.txt").read().strip()
# 4) nunca em dobro: a legenda ja esta nos ultimos posts?
for m in req(f"{G}/{IG}/media?fields=id,caption&limit=10").get("data",[]):
    if (m.get("caption") or "").strip()[:80]==leg[:80]: print("ja estava no perfil:",nome); anota(nome,"PUBLICADO",m["id"]); sys.exit()
# 5) confere o arquivo do Drive
U=f"https://drive.usercontent.google.com/download?id={did}&export=download&confirm=t"
certo={x[0]:x[1] for x in ler(f"{B}/hashes.tsv")}.get(nome) or sys.exit(f"sem hash de {nome}; o Mac ainda nao sincronizou")
for t in range(4):
    c=subprocess.run(["curl","-sL","--max-time","180",U],capture_output=True)
    if hashlib.sha256(c.stdout).hexdigest()==certo: break
    print(f"download {t+1} nao conferiu ({len(c.stdout)} bytes)"); time.sleep(20)
else: sys.exit(f"NAO postei {nome}: download do Drive diferente do aprovado")
if os.environ.get("TESTE"): sys.exit(print("TESTE ok: postaria",nome,"capa",capa))
# 6) publica
par={"video_url":U,"media_type":"REELS","caption":leg,"thumb_offset":capa,"is_ai_generated":"true"}
if TR: par["trial_params"]=json.dumps({"graduation_strategy":"SS_PERFORMANCE"})
else: par["share_to_feed"]="true"
c=req(f"{G}/{IG}/media",par); print("conteiner",c["id"],"(reel de teste)" if TR else "")
for _ in range(40):
    s=req(f"{G}/{c['id']}?fields=status_code").get("status_code"); print(s)
    if s=="FINISHED": break
    if s in("ERROR","EXPIRED"): sys.exit(f"Instagram recusou {nome}: {s}")
    time.sleep(15)
else: sys.exit("ainda processando; nada foi publicado")
anota(nome,"PUBLICANDO",c["id"])
try: m=req(f"{G}/{IG}/media_publish",{"creation_id":c["id"]},t=120)
except Exception as e: sys.exit(f"resposta perdida ({type(e).__name__}); a proxima rodada confere se saiu")
anota(nome,"PUBLICADO",m["id"]); print("PUBLICADO",nome,req(f"{G}/{m['id']}?fields=permalink").get("permalink"))
