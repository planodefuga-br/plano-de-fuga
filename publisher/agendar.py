#!/usr/bin/env python3
"""Põe um Reel na fila do Plano de Fuga. Guia: COMO_PUBLICAR.md

  python3 publisher/agendar.py VIDEO.mp4 --id y-tema-curto --legenda legenda.txt [--falado]
      [--quando "2026-12-29 19:30"] [--audio ID "Título" "Artista"] [--testar]
"""
import argparse, datetime as dt, json, pathlib, re, shutil, subprocess, sys

R = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = R / "docs" / "manifest.json"
BRT = dt.timezone(dt.timedelta(hours=-3))
HORARIOS = [(9, 0), (12, 0), (15, 0), (18, 0), (19, 30), (21, 0)]  # 6 por dia


def git(*a, ok=False):
    r = subprocess.run(["git", *a], cwd=R, capture_output=True, text=True)
    if r.returncode and not ok:
        sys.exit(f"git {' '.join(a)} falhou:\n{r.stderr}")
    return r


def quando(p):
    return dt.datetime.fromisoformat(p["publish_at"].replace("Z", "+00:00"))


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("video", type=pathlib.Path)
ap.add_argument("--id", required=True)
ap.add_argument("--legenda", required=True, type=pathlib.Path)
ap.add_argument("--quando", help="horário de Brasília; sem isso, pega o próximo horário livre")
ap.add_argument("--falado", action="store_true", help="mantém a voz do vídeo em 100 e a música, se houver, em 12")
ap.add_argument("--audio", nargs=3, metavar=("ID", "TITULO", "ARTISTA"))
ap.add_argument("--testar", action="store_true", help="só confere, não grava nem envia")
a = ap.parse_args()

for prog in ("ffmpeg", "ffprobe", "git"):
    if not shutil.which(prog):
        sys.exit(f"falta instalar: {prog}")
if not re.fullmatch(r"y-[a-z0-9-]+", a.id):
    sys.exit("o id começa com y- e só tem letra minúscula, número e hífen")
if not a.testar:
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        sys.exit("tem mudança sem commit neste clone; resolve antes de agendar")
    git("pull", "--rebase", "-q")

fila = json.loads(MANIFEST.read_text())
if any(p["id"] == a.id for p in fila):
    sys.exit(f"o id {a.id} já existe; usa outro")
legenda = a.legenda.read_text().strip()
erros = []
if not legenda or len(legenda) > 2200:
    erros.append("legenda vazia ou com mais de 2200 caracteres")
if chr(0x2014) in legenda or chr(0x2013) in legenda:
    erros.append("legenda com travessão")
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(a.video)],
                                 capture_output=True, text=True, check=True).stdout)
v = next(s for s in info["streams"] if s["codec_type"] == "video")
som = any(s["codec_type"] == "audio" for s in info["streams"])
dur = float(info["format"]["duration"])
if (v["width"], v["height"]) != (1080, 1920):
    erros.append(f"vídeo em {v['width']}x{v['height']}, precisa ser 1080x1920")
if not 3 <= dur <= 180:
    erros.append(f"duração de {dur:.0f} s, precisa ficar entre 3 e 180")
if a.falado and not som:
    erros.append("--falado, mas o vídeo não tem áudio")
if not a.falado and not a.audio:
    erros.append("vídeo sem fala precisa de --audio (lista em COMO_PUBLICAR.md)")

agora = dt.datetime.now(dt.timezone.utc)
ocupados = [quando(p) for p in fila]
livre = lambda t: all(abs((t - o).total_seconds()) >= 3600 for o in ocupados)
if a.quando:
    t = dt.datetime.strptime(a.quando, "%Y-%m-%d %H:%M").replace(tzinfo=BRT).astimezone(dt.timezone.utc)
    if t < agora + dt.timedelta(minutes=20):
        erros.append("o horário precisa ser daqui a 20 minutos ou mais")
    if not livre(t):
        erros.append("já tem post a menos de 1 hora desse horário")
else:
    dia = agora.astimezone(BRT).date()
    t = next(c for n in range(120) for h, m in HORARIOS
             for c in [dt.datetime(dia.year, dia.month, dia.day, h, m, tzinfo=BRT) + dt.timedelta(days=n)]
             if c > agora + dt.timedelta(minutes=30) and livre(c)).astimezone(dt.timezone.utc)
if erros:
    sys.exit("não agendado:\n- " + "\n- ".join(erros))

post = {"id": a.id, "type": "reel", "auto": True, "publish_at": t.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "caption": legenda, "media": [f"reels/{a.id}.mp4"]}
if a.audio:
    post["audio"] = {"audio_id": a.audio[0], "title": a.audio[1], "display_artist": a.audio[2],
                     "volume_audio": 12 if a.falado else 100, "volume_video": 100 if a.falado else 1}
print(json.dumps(post, ensure_ascii=False, indent=1))
print("sai em", t.astimezone(BRT).strftime("%d/%m às %H:%M"), "(Brasília)")
if a.testar:
    sys.exit()

saida = R / "docs" / "reels" / f"{a.id}.mp4"
cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(a.video)]
if not som:
    cmd += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest"]
cmd += ["-map", "0:v:0", "-map", "0:a:0" if som else "1:a:0", "-map_metadata", "-1", "-c:v", "libx264", "-preset", "veryfast",
        "-crf", "22", "-maxrate", "9M", "-bufsize", "18M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
        "-movflags", "+faststart", str(saida)]
subprocess.run(cmd, check=True)
fila.append(post)
MANIFEST.write_text(json.dumps(fila, ensure_ascii=False, indent=1))
git("add", str(saida), str(MANIFEST))
git("commit", "-qm", f"Agenda {a.id}")
for _ in range(4):
    if git("pull", "--rebase", "-q", ok=True).returncode:
        git("rebase", "--abort", ok=True)
        git("reset", "--hard", "origin/main")  # só desfaz o commit acima; o vídeo original continua onde estava
        sys.exit("outra conversa mexeu na fila ao mesmo tempo. Nada foi agendado: roda o mesmo comando de novo")
    if not git("push", "-q", ok=True).returncode:
        print("agendado")
        break
else:
    sys.exit("o push não passou: confere o acesso ao repositório. O post ainda NÃO está na fila")
