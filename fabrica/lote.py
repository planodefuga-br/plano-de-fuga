#!/usr/bin/env python3
"""Fábrica de Reels do Plano de Fuga. Guia: fabrica/COMO_CRIAR.md
  lote.py status                       quantos faltam, fundos menos usados, temas que já saíram
  lote.py montar LOTE.json             monta os vídeos e a folha de aprovação em fabrica/saida/
  lote.py agendar LOTE.json [--tirar 3,7]   só depois do ok do dono
"""
import collections, datetime as dt, json, pathlib, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

F = pathlib.Path(__file__).resolve().parent
R = F.parent
SAIDA = F / "saida"
MANIFEST, STATE = R / "docs/manifest.json", R / "publisher/state.json"
BRT = dt.timezone(dt.timedelta(hours=-3))
HORARIOS = [(9, 0), (12, 0), (15, 0), (18, 0), (19, 30), (21, 0)]
DIAS, MAXIMO, GUARDAR_DIAS = 7, 18, 3
FONTE = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
utc = lambda p: dt.datetime.fromisoformat(p["publish_at"].replace("Z", "+00:00"))


def git(*a, ok=False):
    r = subprocess.run(["git", *a], cwd=R, capture_output=True, text=True)
    if r.returncode and not ok:
        sys.exit(f"git {' '.join(a)} falhou:\n{r.stderr}")
    return r


def livres(fila):
    """Horários vazios de agora até daqui a DIAS dias, com no máximo 6 posts por dia."""
    agora, oc = dt.datetime.now(dt.timezone.utc), [utc(p) for p in fila]
    por_dia = collections.Counter(o.astimezone(BRT).date() for o in oc)
    out, hoje = [], agora.astimezone(BRT).date()
    for n in range(DIAS + 1):
        dia = hoje + dt.timedelta(days=n)
        vagas = len(HORARIOS) - por_dia[dia]
        for h, m in HORARIOS:
            t = dt.datetime(dia.year, dia.month, dia.day, h, m, tzinfo=BRT)
            if vagas > 0 and t > agora + dt.timedelta(minutes=40) and all(abs((t - o).total_seconds()) >= 3600 for o in oc):
                out.append(t); vagas -= 1
    return out


def musicas(fila):
    return {p["audio"]["title"]: p["audio"] for p in fila if (p.get("audio") or {}).get("audio_id") and p["audio"].get("volume_video") == 1}


def quebra(d, t, f, larg=840):
    ws = t.split(); W = lambda x: d.textlength(" ".join(x), font=f)
    def b(l):
        o, a = [], []
        for p in ws:
            if a and W(a + [p]) > l: o.append(a); a = [p]
            else: a = a + [p]
        return o + [a]
    n = len(b(larg)); l = next((l for l in range(200, larg + 1, 10) if len(b(l)) == n and max(map(W, b(l))) <= larg), larg)
    return [" ".join(x) for x in b(l)]


def bandeira(e, h=58):
    im = Image.new("RGBA", (160, 140)); ImageDraw.Draw(im).text((0, 0), e, font=ImageFont.truetype(EMOJI, 109), embedded_color=True)
    im = im.crop(im.getbbox()); return im.resize((int(im.width * h / im.height), h), Image.LANCZOS)


def texto(titulo, linhas, fim, y):
    im = Image.new("RGBA", (1080, 1920)); d = ImageDraw.Draw(im)
    f, fl = ImageFont.truetype(FONTE, 62), ImageFont.truetype(FONTE, 72)
    for l in quebra(d, titulo, f): d.text((540, y), l, font=f, fill="white", anchor="ma"); y += 78
    y += 56; fg = []
    while linhas and max(d.textlength(t, font=fl) + (110 if e else 0) for e, t in linhas) > 900: fl = ImageFont.truetype(FONTE, fl.size - 2)
    for e, t in linhas:
        if e:
            g = bandeira(e); w = g.width + 22 + d.textlength(t, font=fl); x = int((1080 - w) / 2)
            fg.append((g, x, y + 8)); d.text((x + g.width + 22, y), t, font=fl, fill="white")
        else: d.text((540, y), t, font=fl, fill="white", anchor="ma")
        y += 106
    if linhas: y += 44
    for l in quebra(d, fim, f) if fim else []: d.text((540, y), l, font=f, fill="white", anchor="ma"); y += 78
    s = Image.new("RGBA", im.size); s.putalpha(im.split()[3].filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * .85)))
    s.alpha_composite(im)
    for g, x, yy in fg: s.alpha_composite(g, (x, yy))
    return s


def conferir(lote, fila):
    ids, mus, erros = {p["id"] for p in fila}, musicas(fila), []
    for i, p in enumerate(lote, 1):
        e = lambda m: erros.append(f"{i} ({p.get('id')}): {m}")
        if not re.fullmatch(r"a-[a-z0-9-]+", p.get("id", "")): e("id precisa começar com a-")
        if p.get("id") in ids: e("id repetido")
        ids.add(p.get("id"))
        if not (F / p.get("fundo", "?")).is_file(): e("fundo não existe")
        if p.get("musica") not in mus: e("música fora da lista: " + ", ".join(mus))
        tudo = json.dumps(p, ensure_ascii=False)
        if chr(0x2014) in tudo or chr(0x2013) in tudo: e("tem travessão")
        if not p.get("titulo") or not p.get("legenda") or len(p.get("legenda", "")) > 2200: e("falta título ou legenda")
        if len(p.get("linhas", [])) > 5: e("mais de 5 linhas")
        if p.get("linhas") and re.search(r"\d", json.dumps(p["linhas"])) and not p.get("dados"): e("número sem fonte em 'dados'")
    if erros: sys.exit("conserta antes:\n- " + "\n- ".join(erros))


def montar(lote):
    SAIDA.mkdir(exist_ok=True); minis = []
    for i, p in enumerate(lote, 1):
        out, src, L = SAIDA / f"{i:02d}-{p['id']}.mp4", F / p["fundo"], p.get("linhas", [])
        with tempfile.TemporaryDirectory() as t:
            a, b, bg = f"{t}/a.png", f"{t}/b.png", f"{t}/bg.png"
            y = 400 if L else 340
            texto(p["titulo"], L, p.get("fim", ""), y).save(b)
            base = ["ffmpeg", "-nostdin", "-v", "error", "-y"]; laco = ["-loop", "1", "-framerate", "30", "-i"]
            if src.suffix == ".mp4":
                texto(p["titulo"], L, "" if not L else p.get("fim", ""), y).save(a)
                dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(src)], capture_output=True, text=True).stdout)
                ent = ["-i", str(src), *laco, a, *laco, b]
                fc = "[0:v]colorlevels=romax=0.85:gomax=0.85:bomax=0.85[v];[v][1:v]overlay=enable='lt(t,1.2)'[x];[x][2:v]overlay=enable='gte(t,1.2)',format=yuv420p[o]"; som = 3
            else:
                im = ImageOps.fit(Image.open(src).convert("RGB"), (1188, 2112), Image.LANCZOS)
                ImageEnhance.Brightness(im).enhance(.68).save(bg); dur = 8
                ent = [*laco, bg, *laco, b]
                fc = f"[0:v]scale=2376:-1,crop=2160:3840:'(iw-ow)/2':'(ih-oh)*t/{dur}',scale=1080:1920[v];[v][1:v]overlay,format=yuv420p[o]"; som = 2
            subprocess.run([*base, *ent, "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-filter_complex", fc, "-map", "[o]", "-map", f"{som}:a",
                            "-t", str(dur), "-map_metadata", "-1", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "9M", "-bufsize", "18M",
                            "-c:a", "aac", "-movflags", "+faststart", str(out)], check=True)
            mini = f"{t}/m.jpg"; subprocess.run([*base, "-ss", "3", "-i", str(out), "-frames:v", "1", "-vf", "scale=360:-1", mini], check=True)
            m = Image.open(mini).convert("RGB"); d = ImageDraw.Draw(m)
            d.rectangle((0, 0, 70, 58), fill="white"); d.text((35, 29), str(i), font=ImageFont.truetype(FONTE, 42), fill="black", anchor="mm"); minis.append(m)
        print("montado", i, p["id"], flush=True)
    folhas = []
    for k in range(0, len(minis), 6):  # 6 por folha, pra dar pra ler no celular
        g = minis[k:k + 6]; f = Image.new("RGB", (3 * 368, -(-len(g) // 3) * 648), "white")
        for j, m in enumerate(g): f.paste(m, (4 + j % 3 * 368, 4 + j // 3 * 648))
        folhas.append(SAIDA / f"aprovar-{k // 6 + 1}.jpg"); f.save(folhas[-1], quality=88)
    print("folhas:", *folhas)


def agendar(lote, tirar):
    if set(tirar) - set(range(1, len(lote) + 1)): sys.exit("número que não existe no lote")
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip(): sys.exit("tem mudança sem commit neste clone")
    git("pull", "--rebase", "-q"); fila = json.loads(MANIFEST.read_text()); conferir(lote, fila)
    mus, vagas, agora = musicas(fila), livres(fila), dt.datetime.now(dt.timezone.utc)
    bons = [(i, p) for i, p in enumerate(lote, 1) if i not in tirar]
    faltam = [f"{i:02d}-{p['id']}.mp4" for i, p in bons if not (SAIDA / f"{i:02d}-{p['id']}.mp4").is_file()]
    if faltam: sys.exit("roda o montar de novo, faltam: " + ", ".join(faltam))
    if len(vagas) < len(bons): print(f"só tem {len(vagas)} horários livres; os últimos ficam de fora")
    for (i, p), t in zip(bons, vagas):
        nome = f"reels/{p['id']}.mp4"; (R / "docs" / nome).write_bytes((SAIDA / f"{i:02d}-{p['id']}.mp4").read_bytes())
        fila.append({"id": p["id"], "type": "reel", "auto": True, "publish_at": t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                     "caption": p["legenda"].strip(), "media": [nome], "audio": mus[p["musica"]], "fundo": p["fundo"], "tema": p["titulo"]})
        print(t.strftime("%d/%m %H:%M"), i, p["titulo"])
    MANIFEST.write_text(json.dumps(fila, ensure_ascii=False, indent=1))
    pub = json.loads(STATE.read_text())["published"]  # o Pages aguenta 1 GB: tira do site o vídeo que já saiu há dias
    usados = {m for p in fila if p["id"] not in pub or utc(p) > agora - dt.timedelta(days=GUARDAR_DIAS) for m in p["media"]}
    for p in fila:
        for m in p["media"]:
            if m not in usados and re.fullmatch(r"reels/[a-z0-9-]+\.mp4", m): (R / "docs" / m).unlink(missing_ok=True)
    git("add", "-A", "docs", "fabrica/rascunhos"); git("commit", "-qm", f"Agenda lote com {min(len(bons), len(vagas))} Reels")
    for _ in range(4):
        if git("pull", "--rebase", "-q", ok=True).returncode:
            git("rebase", "--abort", ok=True); git("reset", "--hard", "origin/main")
            sys.exit("a fila mudou ao mesmo tempo. Nada foi agendado: roda o agendar de novo")
        if not git("push", "-q", ok=True).returncode: return print("agendado")
    sys.exit("o push não passou: o lote ainda NÃO está na fila")


def status():
    fila = json.loads(MANIFEST.read_text()); v = livres(fila); uso = collections.Counter(p.get("fundo") for p in fila)
    print(f"faltam {len(v)} posts pra fechar 6 por dia nos próximos {DIAS} dias; cria {min(len(v), MAXIMO)} agora")
    print("\nfundos, do menos usado pro mais usado:")
    for f in sorted((str(x.relative_to(F)) for d in ("fundos", "clipes") for x in (F / d).iterdir()), key=lambda f: (uso[f], f)): print(uso[f], f)
    print("\nmúsicas:", " | ".join(musicas(fila)))
    print("\ntemas que já saíram ou estão na fila (não repetir):")
    for p in fila: print("-", p["id"], "|", p.get("tema") or p["caption"].split("\n")[0][:110])


if __name__ == "__main__":
    c = sys.argv[1] if len(sys.argv) > 1 else ""
    if c == "status": git("pull", "--rebase", "-q", ok=True); status()
    elif c in ("montar", "agendar"):
        lote = json.loads(pathlib.Path(sys.argv[2]).read_text())
        if c == "montar": conferir(lote, json.loads(MANIFEST.read_text())); montar(lote)
        else: agendar(lote, [int(x) for x in re.findall(r"\d+", sys.argv[sys.argv.index("--tirar") + 1])] if "--tirar" in sys.argv else [])
    else: sys.exit(__doc__)
