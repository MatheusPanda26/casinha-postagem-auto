#!/bin/zsh
# Roda no Mac (launchd, de hora em hora, e quando ligar). A postagem em si e feita pelo GitHub (nuvem/postar_nuvem.py).
# 1) baixa o postados.tsv da nuvem  2) move os postados para POSTADOS no Drive  3) manda videos novos (legenda + hash) para a fila da nuvem
export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
cd "$HOME/postador-casinha" || exit 1
exec >> logs/sincronizar.log 2>&1
echo "=== $(date) ==="
find .trava-sync -maxdepth 0 -mmin +30 -exec rmdir {} \; 2>/dev/null
mkdir .trava-sync 2>/dev/null || { echo "ja rodando"; exit 0; }
trap "rmdir .trava-sync" EXIT
git pull -q --rebase --autostash || { echo "pull falhou"; exit 1; }
/usr/bin/env python3 - <<'PY'
import hashlib,os,subprocess
B=os.getcwd(); POSTADOS="1iRPGHepBXLXufZ0lvaJt4OnFe4ceO8oG"
fila=[l.rstrip("\n").split("\t") for f in ("fila.tsv","fila-teste.tsv") if os.path.exists(f) for l in open(f) if l.strip() and not l.startswith("#")]
ids={x[0]:x[2] for x in fila}
hs={l.split("\t")[0]:l.split("\t")[1].strip() for l in open("hashes.tsv")} if os.path.exists("hashes.tsv") else {}
for n in ids:
    if n not in hs and os.path.exists(f"fila/{n}.mp4"): hs[n]=hashlib.sha256(open(f"fila/{n}.mp4","rb").read()).hexdigest()
open("hashes.tsv","w").write("".join(f"{n}\t{h}\n" for n,h in hs.items()))
mov=set(open("movidos.txt").read().split()) if os.path.exists("movidos.txt") else set()
post=[l.split("\t")[1] for l in open("postados.tsv") if "\tPUBLICADO\t" in l]
for n in post:
    if n in mov or n not in ids: continue
    try: m=subprocess.run(["claude","-p",f"Chame a ferramenta update_file do Google Drive uma unica vez com fileId={ids[n]} e parentId={POSTADOS}. Nao faca mais nada. Responda MOVIDO se deu certo ou o erro.","--allowedTools","mcp__claude_ai_Google_Drive__update_file","ToolSearch","--max-turns","20"],capture_output=True,text=True,timeout=240,stdin=subprocess.DEVNULL).stdout
    except subprocess.TimeoutExpired: m=""
    print("drive",n,"MOVIDO" if "MOVIDO" in m else "falhou: "+m.strip()[-200:],flush=True)
    if "MOVIDO" in m: open("movidos.txt","a").write(n+"\n")
PY
for f in fila.tsv fila-teste.tsv hashes.tsv fila/*.txt(N) agenda-*.txt(N) PAUSADO nuvem .github .gitignore sincronizar.sh; do git add -A -- "$f" 2>/dev/null; done
git diff --cached --quiet || { git commit -qm "fila atualizada pelo Mac"; for i in 1 2 3; do git push -q && break; git pull -q --rebase; done; }
# reforco: com o Mac ligado, cutuca a nuvem perto de cada horario (o GitHub as vezes atrasa o agendado). A nuvem decide se e hora.
H=$(date +%H); M=$(date +%M)
case $H in 08|11|14|17) [ $M -ge 5 ] && [ $M -le 59 ] && gh workflow run postar -R MatheusPanda26/casinha-postagem-auto >/dev/null 2>&1 && echo "cutuquei a nuvem";; esac
echo "ok"
