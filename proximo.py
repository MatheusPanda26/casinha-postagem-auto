"""Chamado pelo launchd as 8h, 11h, 14h, 17h e 20h (com novas tentativas 30 e 60 min depois). Publica o proximo da fila.tsv e move o arquivo para POSTADOS no Drive.
fila.tsv: nome <tab> capa_ms <tab> id_no_drive. A fila e preenchida por ~/casinhanoesquema/estudio/criar.py. VETO: se o Matheus apagar o video do Drive ou tirar da pasta 11. INSTA, ele nao e postado. --ver mostra a fila sem postar."""
import json,os,subprocess,sys,time,urllib.request,datetime as dt,hashlib,fcntl
B=os.path.dirname(os.path.abspath(__file__));POSTADOS="1iRPGHepBXLXufZ0lvaJt4OnFe4ceO8oG"
def avisa(m): print(dt.datetime.now().strftime("%F %T"),m,flush=True); subprocess.run(["osascript","-e",'on run a\ndisplay notification (item 1 of a) with title "Casinha no Esquema"\nend run',m],capture_output=True)
log=[l.rstrip("\n").split("\t") for l in open(f"{B}/postados.tsv")] if os.path.exists(f"{B}/postados.tsv") else []
HORAS=(8,11,14,17,20)  # um post por horario, nunca antes das 8h
def mover(did,nome):
    try: m=subprocess.run(["claude","-p",f"Chame a ferramenta update_file do Google Drive uma unica vez com fileId={did} e parentId={POSTADOS}. Nao faca mais nada. Responda MOVIDO se deu certo ou o erro.","--allowedTools","mcp__claude_ai_Google_Drive__update_file","ToolSearch","--max-turns","20"],capture_output=True,text=True,timeout=240,cwd=B,stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired: avisa(f"{nome} foi postado, mas nao consegui mover no Drive"); return
    print("drive:",m.stdout.strip()[-300:],m.stderr.strip()[-300:],flush=True)
    if "MOVIDO" not in m.stdout: avisa(f"{nome} foi postado, mas nao consegui mover no Drive")
def conferir(fila):
    """Mac dormiu no meio da publicacao: pergunta ao Instagram se o video saiu. Saiu: registra e move. Nao saiu: volta para a fila."""
    fim={l[1]:l for l in log}
    for nome,l in fim.items():
        if l[2]!="PUBLICANDO": continue
        T=subprocess.run(["security","find-generic-password","-a","casinhanoesquema","-s","postador-casinha-instagram","-w"],capture_output=True,text=True).stdout.strip()
        try: st=json.load(urllib.request.urlopen(urllib.request.Request(f"https://graph.facebook.com/v27.0/{l[3]}?fields=status_code",headers={"Authorization":"Bearer "+T}),timeout=60)).get("status_code")
        except Exception as e: avisa(f"Nao consegui conferir se {nome} saiu ({type(e).__name__})"); sys.exit(1)
        print("conferindo",nome,st,flush=True)
        if st=="PUBLISHED":
            n=[l[0],nome,"PUBLICADO",l[3]]; log.append(n); open(f"{B}/postados.tsv","a").write("\t".join(n)+"\n")
            for x in fila:
                if x[0]==nome: mover(x[2],nome)
        elif st in("FINISHED","ERROR","EXPIRED"):
            log.remove(l); open(f"{B}/postados.tsv.tmp","w").write("".join("\t".join(x)+"\n" for x in log)); os.replace(f"{B}/postados.tsv.tmp",f"{B}/postados.tsv")
        else: print("ainda publicando, espero a proxima rodada"); sys.exit()
fila=[l.rstrip("\n").split("\t") for l in open(f"{B}/fila.tsv") if l.strip() and not l.startswith("#")]
pend=[x for x in fila if x[0] not in {l[1] for l in log}]
if "--ver" in sys.argv: print("\n".join("  ".join(x) for x in pend) or "fila vazia"); sys.exit()
trava=open(f"{B}/.trava","w")
try: fcntl.flock(trava,fcntl.LOCK_EX|fcntl.LOCK_NB)
except BlockingIOError: sys.exit("ja esta rodando")
if os.path.exists(f"{B}/PAUSADO"): avisa("Postagem pausada"); sys.exit()
conferir(fila); pend=[x for x in fila if x[0] not in {l[1] for l in log}]
ult=max((dt.datetime.fromisoformat(l[0]) for l in log if l[2]=="PUBLICADO"),default=dt.datetime(2000,1,1))
agora=dt.datetime.now(); JA="--ja" in sys.argv  # --ja: Matheus pediu para postar agora
# agenda-AAAA-MM-DD.txt (ex.: "18:30 20:00") troca os horarios so daquele dia
ag=f"{B}/agenda-{agora:%F}.txt"; esp=os.path.exists(ag)
H=[tuple(map(int,x.split(":"))) for x in open(ag).read().split()] if esp else [(h,0) for h in HORAS]
MIN=60 if esp else 105
if not JA and agora-ult<dt.timedelta(minutes=MIN): print(f"ultimo post foi ha menos de {MIN} min, pulando"); sys.exit()
slot=ult+dt.timedelta(seconds=1) if JA else max((agora.replace(hour=h,minute=m,second=0,microsecond=0) for h,m in H if (h,m)<=(agora.hour,agora.minute)),default=None)
if slot is None or ult>=slot: print("o post deste horario ja saiu (ou ainda nao sao 8h), pulando"); sys.exit()
if not pend: avisa("Fila vazia: nenhum video liberado para postar"); sys.exit()
PASTA="1FQUNE_gkBwOyPySKGR5hwW-bn822OHfb"
def situacao(did):
    """ok | vetado | None (nao deu para saber). Primeiro olha a lista publica da pasta (nao gasta Claude)."""
    h=subprocess.run(["curl","-sL","--max-time","60",f"https://drive.google.com/embeddedfolderview?id={PASTA}"],capture_output=True,text=True).stdout
    if POSTADOS in h: r="ok" if did in h else "vetado"; print("drive (lista):",r,flush=True); return r
    for _ in range(2):
        try: o=subprocess.run(["claude","-p",f"Chame get_file_metadata do Google Drive com fileId={did} e excludeContentSnippets=true. Responda so: PASTA=<parentId> LIXEIRA=<trashed true ou false>. Se o arquivo nao existir, responda NAO_EXISTE. Se for outro erro, responda ERRO.","--allowedTools","mcp__claude_ai_Google_Drive__get_file_metadata","ToolSearch","--max-turns","20"],capture_output=True,text=True,timeout=180,cwd=B,stdin=subprocess.DEVNULL).stdout
        except subprocess.TimeoutExpired: continue
        print("drive:",o.strip()[-200:],flush=True)
        if "NAO_EXISTE" in o: return "vetado"
        if "PASTA=" in o.replace("`",""): return "ok" if PASTA in o and "true" not in o.lower() else "vetado"
while pend:
    s=situacao(pend[0][2])
    if s=="ok": break
    if s is None: avisa("NAO postei: nao consegui consultar o Drive"); sys.exit(1)
    open(f"{B}/postados.tsv","a").write(f"{time.strftime('%F %T')}\t{pend[0][0]}\tVETADO\t-\n"); avisa(f"{pend[0][0]} saiu da pasta do Drive, entao nao vou postar"); pend.pop(0)
if not pend: avisa("Fila vazia"); sys.exit()
nome,capa,did=pend[0][:3]; U=f"https://drive.usercontent.google.com/download?id={did}&export=download&confirm=t"
certo=hashlib.sha256(open(f"{B}/fila/{nome}.mp4","rb").read()).hexdigest()
for t in range(4):  # Mac fechado no meio do download corta o arquivo: baixa de novo
    c=subprocess.run(["curl","-sL","--max-time","180",U],capture_output=True)
    if hashlib.sha256(c.stdout).hexdigest()==certo: break
    print(f"download {t+1} nao conferiu: curl {c.returncode}, {len(c.stdout)} bytes",flush=True); time.sleep(20)
else: avisa(f"NAO postei {nome}: download do Drive incompleto ou diferente do aprovado"); sys.exit(1)
p=subprocess.run([sys.executable,f"{B}/postar.py",nome,capa,U],capture_output=True,text=True); print(p.stdout,p.stderr,flush=True)
if "PUBLICADO" not in p.stdout: avisa(f"FALHOU ao postar {nome}. Veja o log."); sys.exit(1)
avisa(f"Postado: {nome}. Restam {len(pend)-1} na fila.")
mover(did,nome)
