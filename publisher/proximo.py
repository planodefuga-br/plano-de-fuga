"""Imprime quantos segundos faltam pro próximo post da fila (0 = já está na hora, -1 = fila vazia)."""
import datetime as dt
import json
import pathlib

R = pathlib.Path(__file__).resolve().parent.parent
m = json.loads((R / "docs" / "manifest.json").read_text())
s = json.loads((R / "publisher" / "state.json").read_text())
agora = dt.datetime.now(dt.timezone.utc)
falta = []
for p in m if isinstance(m, list) else m["posts"]:
    if not p.get("auto") or p["id"] in s["published"] or s.get("failures", {}).get(p["id"], 0) >= 3:
        continue
    d = (dt.datetime.fromisoformat(p["publish_at"].replace("Z", "+00:00")) - agora).total_seconds()
    if d > -11 * 3600:
        falta.append(max(0, int(d)))
print(min(falta) if falta else -1)
