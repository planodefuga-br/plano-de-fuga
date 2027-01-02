"""Só leitura: mostra os números dos posts publicados. Não publica nem grava nada."""
import json
from publish import call, conta_instagram, STATE

ig, user, _ = conta_instagram()
c = call("GET", ig, fields="followers_count,media_count")
out = {"conta": user, "seguidores": c.get("followers_count"), "posts": c.get("media_count"), "itens": []}
nomes = {v.get("media_id"): k for k, v in json.loads(STATE.read_text())["published"].items() if v.get("media_id")}
r = call("GET", f"{ig}/media", fields="id,permalink,timestamp,media_product_type,like_count,comments_count", limit=100)
for m in r.get("data", []):
    d = {"nome": nomes.get(m["id"], "?"), "quando": m["timestamp"], "link": m["permalink"],
         "curtidas": m.get("like_count"), "comentarios": m.get("comments_count")}
    mets = "reach,saved,shares,views"
    if m.get("media_product_type") == "REELS":
        mets += ",ig_reels_avg_watch_time"
    try:
        for x in call("GET", f"{m['id']}/insights", metric=mets).get("data", []):
            d[x["name"]] = x["values"][0]["value"]
    except Exception as e:
        d["erro_insights"] = str(e)[:220]
    out["itens"].append(d)
print("NUMEROS " + json.dumps(out, ensure_ascii=False))

try:
    print("PERMISSOES " + json.dumps([x["permission"] for x in call("GET", "me/permissions").get("data", []) if x.get("status") == "granted"]))
except Exception as e:
    print("PERMISSOES erro " + str(e)[:300])
