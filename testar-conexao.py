import json, subprocess, urllib.request, urllib.error
T = subprocess.run(["security","find-generic-password","-a","casinhanoesquema","-s","postador-casinha-instagram","-w"],capture_output=True,text=True).stdout.strip()
def get(p, host="graph.facebook.com"):
    r = urllib.request.Request(f"https://{host}/v27.0/{p}", headers={"Authorization":"Bearer "+T})
    try: return json.load(urllib.request.urlopen(r, timeout=30))
    except urllib.error.HTTPError as e: return {"HTTP":e.code, "corpo":e.read().decode()[:600]}
def show(n, d): print(n, json.dumps(d, ensure_ascii=False).replace(T, "***"))
show("me", get("me?fields=id,name,client_business_id"))
show("permissoes", get("me/permissions"))
a = get("me/assigned_instagram_accounts?fields=id,username")
show("contas", a)
for c in a.get("data", []):
    show("conta", get(f"{c['id']}?fields=id,username,name,followers_count,media_count"))
    show("limite", get(f"{c['id']}/content_publishing_limit?fields=config,quota_usage"))
