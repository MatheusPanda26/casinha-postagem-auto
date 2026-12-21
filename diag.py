import json,subprocess,urllib.request,urllib.error,urllib.parse,os
T=subprocess.run(["security","find-generic-password","-a","casinhanoesquema","-s","postador-casinha-instagram","-w"],capture_output=True,text=True).stdout.strip()
def r(u,d=None):
    if d: d=urllib.parse.urlencode(d).encode()
    try:return json.load(urllib.request.urlopen(urllib.request.Request(u,data=d,headers={"Authorization":"Bearer "+T}),timeout=60))
    except urllib.error.HTTPError as e:return e.read().decode()[:600]
G="https://graph.facebook.com/v27.0"
print("status antigo",r(f"{G}/17941401948144592?fields=id,status,status_code,video_status"))
f="fila/001-inquilino.mp4"; n=os.path.getsize(f)
c=r(f"{G}/17841464337741110/media",{"upload_type":"resumable","media_type":"REELS","caption":open("fila/001-inquilino.txt").read().strip(),"share_to_feed":"true","thumb_offset":"2000","is_ai_generated":"true"})
print({k:v for k,v in c.items()} if isinstance(c,dict) else c)
# curl igual ao exemplo da documentacao; cabecalho com a chave via stdin
p=subprocess.run(["curl","-sS","-i","-X","POST",c["uri"],"-H","@-","-H","offset: 0","-H",f"file_size: {n}","--data-binary","@"+f],input=f"Authorization: OAuth {T}\n",capture_output=True,text=True)
print((p.stdout+p.stderr).replace(T,"***")[-1500:])
print("status novo",r(f"{G}/{c['id']}?fields=id,status,status_code,video_status"))
