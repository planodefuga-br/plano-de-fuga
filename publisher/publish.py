"""Publica no Instagram o que já passou do horário no docs/manifest.json.

Usa a "API com Login do Facebook" (graph.facebook.com), que permite anexar
música com a Audio API. Estado em publisher/state.json (commitado pelo workflow).

Env:
  IG_TOKEN   token de usuário de longa duração (secret)
  PAGES_URL  ex.: https://planodefuga-br.github.io/plano-de-fuga
  DRY_RUN    "1" = só testa: confere a conta, busca o áudio e grava publisher/teste.json

No manifest, um Reel pode ter:
  "teste": true  publica como Reel de teste (trial_params); "graduacao": "MANUAL" ou "SS_PERFORMANCE"
  "audio": {"busca": "Happy Nation", "volume_audio": 100, "volume_video": 0}
Se a Audio API achar a música, ela é anexada (e o som do vídeo vai a volume_video).
Se não achar, o Reel sai com a faixa que já está embutida no MP4.
"""
import json, os, sys, time, pathlib, urllib.request, urllib.parse, urllib.error, datetime as dt

ROOT = pathlib.Path(__file__).resolve().parents[1]
STATE = ROOT / "publisher" / "state.json"
TESTE = ROOT / "publisher" / "teste.json"
GRAPH = "https://graph.facebook.com/v22.0"
TOKEN = os.environ.get("IG_TOKEN", "")
BASE = os.environ.get("PAGES_URL", "").rstrip("/")
LATE_H = 12  # o agendador do GitHub atrasa 3 a 5 h; acima disso pula
DRY = os.environ.get("DRY_RUN") == "1"
AUDIO_TESTE = os.environ.get("AUDIO_TESTE", "Happy Nation")


def call(method, path, **params):
    params["access_token"] = TOKEN
    data = urllib.parse.urlencode(params)
    url = f"{GRAPH}/{path}"
    if method == "GET":
        req = urllib.request.Request(url + "?" + data)
    else:
        req = urllib.request.Request(url, data=data.encode(), method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{method} {path}: {e.code} {e.read().decode()[:500]}")


def conta_instagram():
    """Acha a conta do Instagram ligada à página do Facebook."""
    pages = call("GET", "me/accounts", fields="name,instagram_business_account{id,username}")
    for p in pages.get("data", []):
        ig = p.get("instagram_business_account")
        if ig:
            return ig["id"], ig.get("username"), p.get("name")
    raise RuntimeError("nenhuma página com Instagram ligado: " + json.dumps(pages)[:300])


def buscar_audio(ig, busca):
    r = call("GET", "ig_audio", audio_type="music", user_id=ig, search_query=busca)
    return r.get("data", [])


def wait_ready(cid, video=False):
    for _ in range(60 if video else 20):
        s = call("GET", cid, fields="status_code").get("status_code")
        if s == "FINISHED":
            return
        if s in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"container {cid}: {s}")
        time.sleep(5 if video else 3)
    raise RuntimeError(f"container {cid} não ficou pronto")


def esperar_midia(post, limite_s=420):
    """Espera o GitHub Pages servir todas as mídias do post (deploy leva 1 a 3 min)."""
    fim = time.time() + limite_s
    while True:
        faltando = []
        for m in post["media"]:
            try:
                req = urllib.request.Request(f"{BASE}/{m}", method="HEAD")
                with urllib.request.urlopen(req, timeout=20) as r:
                    if r.status != 200:
                        faltando.append(m)
            except Exception:
                faltando.append(m)
        if not faltando:
            return True
        if time.time() > fim:
            print("mídia ainda não está no Pages:", faltando)
            return False
        time.sleep(20)


def publish(ig, post):
    if post["type"] == "carousel":
        kids = [call("POST", f"{ig}/media", image_url=f"{BASE}/{m}", is_carousel_item="true")["id"] for m in post["media"]]
        for k in kids:
            wait_ready(k)
        c = call("POST", f"{ig}/media", media_type="CAROUSEL", children=",".join(kids), caption=post["caption"])["id"]
        wait_ready(c)
    elif post["type"] == "reel":
        params = dict(media_type="REELS", video_url=f"{BASE}/{post['media'][0]}", caption=post["caption"])
        if post.get("teste"):
            # Reel de teste: só quem não segue vê. Se a conta não puder, dá erro e não sai como Reel normal.
            params["trial_params"] = json.dumps({"graduation_strategy": post.get("graduacao", "MANUAL")})
        else:
            params["share_to_feed"] = "true"
        a = post.get("audio")
        if a:
            try:
                achados = buscar_audio(ig, a["busca"])
            except Exception as e:
                print("Audio API falhou, segue com a faixa do vídeo:", e)
                achados = []
            if achados:
                params["audio_configuration"] = json.dumps({
                    "audio_id": achados[0]["audio_id"],
                    "audio_volume": a.get("volume_audio", 100),
                    "video_volume": a.get("volume_video", 0),
                })
                print("áudio da API:", achados[0].get("title"), "-", achados[0].get("display_artist"))
            else:
                print("áudio não achado na API, segue com a faixa que já está no vídeo")
        c = call("POST", f"{ig}/media", **params)["id"]
        wait_ready(c, video=True)
    else:
        raise RuntimeError("tipo desconhecido " + post["type"])
    return call("POST", f"{ig}/media_publish", creation_id=c)["id"]


def variantes_audio(ig):
    """Diagnóstico: a busca de música volta vazia. Tenta outras versões da API e o token da página. Não guarda token."""
    res = {}
    tokens = {"usuario": TOKEN}
    try:
        for p in call("GET", "me/accounts", fields="access_token,instagram_business_account").get("data", []):
            if (p.get("instagram_business_account") or {}).get("id") == ig:
                tokens["pagina"] = p.get("access_token")
        res["permissoes"] = [x["permission"] for x in call("GET", "me/permissions").get("data", []) if x.get("status") == "granted"]
    except Exception as e:
        res["erro_preparo"] = str(e)[:200]
    for v in ("v22.0", "v24.0", "v25.0", "v26.0"):
        for nome, tk in tokens.items():
            for q in ("love", None):
                par = {"audio_type": "music", "user_id": ig, "access_token": tk}
                if q:
                    par["search_query"] = q
                url = f"https://graph.facebook.com/{v}/ig_audio?" + urllib.parse.urlencode(par)
                try:
                    with urllib.request.urlopen(url, timeout=40) as r:
                        d = json.loads(r.read())
                    itens = d.get("data", [])
                    res[f"{v} {nome} {q}"] = [f"{x.get('title')} - {x.get('display_artist')}" for x in itens[:5]] or ("vazio; chaves: " + ",".join(d.keys()))
                except urllib.error.HTTPError as e:
                    try:
                        m = json.loads(e.read()).get("error", {})
                        res[f"{v} {nome} {q}"] = f"ERRO {e.code}/{m.get('code')}/{m.get('error_subcode')}: {str(m.get('message'))[:160]}"
                    except Exception:
                        res[f"{v} {nome} {q}"] = f"ERRO {e.code}"
                except Exception as e:
                    res[f"{v} {nome} {q}"] = "ERRO " + type(e).__name__
    return res


def teste():
    """Modo só testar: não publica nada, grava o diagnóstico em publisher/teste.json."""
    out = {"quando": dt.datetime.now(dt.timezone.utc).isoformat(), "token_presente": bool(TOKEN)}
    try:
        ig, user, page = conta_instagram()
        out.update(conta=user, pagina=page, ok_conta=True)
        try:
            out["perfil"] = call("GET", ig, fields="followers_count,media_count")
        except Exception as e:
            out["perfil"] = "ERRO: " + str(e)[:300]
        try:
            r = call("GET", "ig_audio", audio_type="original_sound", user_id=ig).get("data", [])
            out["audio_original"] = len(r)
        except Exception as e:
            out["audio_original"] = "ERRO: " + str(e)[:300]
        out["variantes"] = variantes_audio(ig)
        out["audio"] = {}
        for busca in [AUDIO_TESTE, "Ace of Base", "Happy Nation Ace of Base", None]:
            chave = busca or "(em alta, sem busca)"
            try:
                if busca:
                    achados = buscar_audio(ig, busca)
                else:
                    achados = call("GET", "ig_audio", audio_type="music", user_id=ig).get("data", [])
                out["audio"][chave] = [
                    {k: x.get(k) for k in ("audio_id", "title", "display_artist", "duration_in_ms")} for x in achados[:6]
                ]
            except Exception as e:
                out["audio"][chave] = "ERRO: " + str(e)[:300]
        try:
            lim = call("GET", f"{ig}/content_publishing_limit", fields="quota_usage,config")
            out["limite_publicacao"] = lim.get("data")
        except Exception as e:
            out["limite_erro"] = str(e)[:300]
    except Exception as e:
        out.update(ok_conta=False, erro=str(e)[:500])
    TESTE.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out, indent=1, ensure_ascii=False))


def main():
    if DRY:
        return teste()
    state = json.loads(STATE.read_text()) if STATE.exists() else {"published": {}, "failures": {}}
    ig, user, _ = conta_instagram()
    print("conta:", user)
    manifest = json.loads((ROOT / "docs" / "manifest.json").read_text())
    now = dt.datetime.now(dt.timezone.utc)
    when = lambda p: dt.datetime.fromisoformat(p["publish_at"].replace("Z", "+00:00"))
    due = [p for p in manifest if p.get("auto", True) and p["id"] not in state["published"]
           and state["failures"].get(p["id"], 0) < 3 and when(p) <= now]
    due.sort(key=lambda p: p["publish_at"])
    erro = False
    for p in due:
        late = (now - when(p)).total_seconds() / 3600
        if late > LATE_H:
            state["published"][p["id"]] = {"skipped": "atrasado", "at": now.isoformat()}
            print("pulado (atrasado):", p["id"])
            continue
        if not esperar_midia(p):
            print("adiado (Pages ainda não publicou):", p["id"])
            break
        try:
            mid = publish(ig, p)
            state["published"][p["id"]] = {"media_id": mid, "at": now.isoformat()}
            print("publicado:", p["id"], mid)
            STATE.write_text(json.dumps(state, indent=1))
            time.sleep(60)  # todos os atrasados na mesma execução, com 1 min entre eles
        except Exception as e:
            state["failures"][p["id"]] = state["failures"].get(p["id"], 0) + 1
            print("ERRO:", p["id"], e, file=sys.stderr)
            erro = True
    if not due:
        print("nada pra publicar agora")
    STATE.write_text(json.dumps(state, indent=1))
    if erro:
        sys.exit(1)


if __name__ == "__main__":
    main()
