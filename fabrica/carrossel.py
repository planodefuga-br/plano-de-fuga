#!/usr/bin/env python3
"""Monta carrosseis (1080x1350) a partir de um JSON.
  python3 fabrica/carrossel.py lote.json PASTA_SAIDA
JSON: [{"id","caption","dados":[links],"slides":[{"foto","topo","num","sub","y"}]}]
"foto" e caminho absoluto ou nome em fabrica/fundos. Slide sem "num" mostra "topo" grande.
Nao mexe na fila: so agende depois do ok do dono."""
import json, pathlib, re, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
R = pathlib.Path(__file__).resolve().parent
L = "/usr/share/fonts/truetype/liberation/LiberationSans-%s.ttf"
EMO = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
W, H = 1080, 1350

def quebra(d, t, f, larg):
    out = []
    for par in t.split("\n"):
        l = ""
        for p in par.split(" "):
            n = (l + " " + p).strip()
            if d.textlength(n, font=f) > larg and l: out.append(l); l = p
            else: l = n
        out.append(l)
    return out

def equilibra(d, t, f, larg):
    ls = quebra(d, t, f, larg); w = larg
    while w > 300 and len(quebra(d, t, f, w - 20)) == len(ls) and max(d.textlength(l, font=f) for l in quebra(d, t, f, w - 20)) <= w - 20: w -= 20
    return quebra(d, t, f, w)

def bandeira(b, h):
    f = ImageFont.truetype(EMO, 109); t = Image.new("RGBA", (160, 140)); ImageDraw.Draw(t).text((0, 0), b, font=f, embedded_color=True)
    t = t.crop(t.getbbox()); return t.resize((int(h * t.width / t.height), h), Image.LANCZOS)

def slide(s, sai):
    p = pathlib.Path(s["foto"]); p = p if p.is_absolute() else R / "fundos" / (s["foto"] + ".jpg")
    im = ImageOps.fit(ImageOps.exif_transpose(Image.open(p)).convert("RGB"), (W, H), Image.LANCZOS, centering=(.5, s.get("y", .6)))
    g = Image.new("L", (1, H)); [g.putpixel((0, y), int(255 * (.46 if y < 650 else max(.05, .46 - (y - 650) / 450 * .41)))) for y in range(H)]
    im = Image.composite(Image.new("RGB", (W, H), (8, 12, 20)), im, g.resize((W, H)))
    c = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(c); itens = []
    if s.get("num"):
        itens.append((s["topo"], ImageFont.truetype(L % "Bold", 62), 74, 30, s.get("b")))
        z = 190
        while d.textlength(s["num"], font=ImageFont.truetype(L % "Bold", z)) > 920: z -= 4
        itens.append((s["num"], ImageFont.truetype(L % "Bold", z), int(z * 1.05), 26, None))
    else: itens.append((s["topo"], ImageFont.truetype(L % "Bold", s.get("z", 88)), int(s.get("z", 88) * 1.12), 36, None))
    if s.get("sub"): itens.append((s["sub"], ImageFont.truetype(L % "Regular", 48), 60, 0, None))
    y = 170
    for t, f, lh, gap, b in itens:
        for l in equilibra(d, t, f, 900):
            if b:
                e = bandeira(b, 58); tw = d.textlength(l, font=f); x = (W - tw - e.width - 20) / 2
                c.alpha_composite(e, (int(x), y + 6)); d.text((x + e.width + 20, y), l, font=f, fill="white")
            else: d.text((W / 2, y), l, font=f, fill="white", anchor="ma")
            y += lh
        y += gap
    if y > 1000: print("AVISO texto longo:", sai)
    som = Image.new("RGBA", (W, H)); som.putalpha(c.split()[3].filter(ImageFilter.GaussianBlur(10)))
    im = im.convert("RGBA"); im.alpha_composite(som); im.alpha_composite(c); im.convert("RGB").save(sai, quality=92)

if __name__ == "__main__":
    out = pathlib.Path(sys.argv[2])
    for k in json.load(open(sys.argv[1])):
        tudo = k["caption"] + "".join(str(s.get(c, "")) for s in k["slides"] for c in ("topo", "num", "sub"))
        assert not re.search("[\u2013\u2014]", tudo), "travessao em " + k["id"]
        (out / k["id"]).mkdir(parents=True, exist_ok=True)
        fs = []
        for i, s in enumerate(k["slides"], 1):
            f = out / k["id"] / f"{i:02d}.jpg"; slide(s, f); fs.append(f)
        d = ImageDraw.Draw(Image.new("RGB", (1, 1))); f = ImageFont.truetype(L % "Regular", 26); LW = len(fs) * 370 - 60
        leg = quebra(d, k["caption"], f, LW)
        F = Image.new("RGB", (len(fs) * 370 - 10, 490 + 34 * len(leg)), "white")
        for i, l in enumerate(leg): ImageDraw.Draw(F).text((24, 470 + 34 * i), l, font=f, fill="black")
        for i, f in enumerate(fs): F.paste(Image.open(f).resize((360, 450), Image.LANCZOS), (i * 370, 0))
        F.save(out / f"aprovar-{k['id']}.jpg", quality=88)
