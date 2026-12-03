"""Reels animados de mensagens (Natal / Ano Novo) do Eu Amo Lauro.

Uso:  python3 scripts/festivo.py natal|anonovo
Saida: posts/<slug>/reel.mp4, reel-capa.jpg, story.jpg, feed.jpg
"""
import os, sys, math, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAVY = (3, 43, 68); DEEP = (1, 18, 32); GREEN = (146, 211, 85); RED = (226, 46, 13)
WHITE = (255, 255, 255); GOLD = (255, 205, 90); SOFT = (200, 215, 225)
W, H, FPS = 1080, 1920, 30


def font(weight, size):
    return ImageFont.truetype(os.path.join(ROOT, "fonts", f"Poppins-{weight}.ttf"), size)


LOGO = Image.open(os.path.join(ROOT, "brand", "logo-branco.png")).convert("RGBA")


def logo(width):
    r = width / LOGO.width
    return LOGO.resize((width, int(LOGO.height * r)), Image.LANCZOS)


def ease(t):
    t = max(0.0, min(1.0, t)); return 0.5 - 0.5 * math.cos(math.pi * t)


def back(t):  # ease-out com leve "pulo"
    t = max(0.0, min(1.0, t)); c = 1.70158
    return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2


# ---------------- fundo e moldura ----------------
def gradient(w, h, top=NAVY, bottom=DEEP):
    y = np.linspace(0, 1, h)[:, None]
    x = np.linspace(-1, 1, w)[None, :]
    v = np.clip(y ** 1.2 + 0.18 * x ** 2, 0, 1)
    arr = np.zeros((h, w, 3))
    for c in range(3):
        arr[..., c] = top[c] * (1 - v) + bottom[c] * v
    return Image.fromarray(arr.astype("uint8")).convert("RGBA")


def frame_chrome(img, footer_on=True):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 16, img.height), fill=GREEN)
    lg = logo(230)
    img.alpha_composite(lg, (img.width - lg.width - 70, 150))
    if footer_on:
        fh = 92
        d.rectangle((0, img.height - fh, img.width, img.height), fill=RED)
        f = font("SemiBold", 30)
        d.text((60, img.height - fh / 2), "euamolauro.com.br", font=f, fill=WHITE, anchor="lm")
        d.text((img.width - 60, img.height - fh / 2), "@euamolauro", font=f, fill=WHITE, anchor="rm")


# ---------------- texto com destaque *verde* ----------------
def tokens(text):
    out, hi, prev = [], False, " "
    for i, part in enumerate(text.split("*")):
        for j, w in enumerate(part.split(" ")):
            if w == "":
                continue
            glue = bool(j == 0 and out and part[:1] != " " and prev[-1:] != " ")
            out.append([w, hi, glue])
        prev = part or prev
        hi = not hi
    return out


def wrap(text, fnt, max_w):
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    words = []
    for w, hi, glue in tokens(text):
        if glue and words:
            words[-1].append((w, hi))
        else:
            words.append([(w, hi)])
    lines, cur = [], []
    def width(ws):
        s = " ".join("".join(p[0] for p in g) for g in ws)
        return d.textlength(s, font=fnt)
    for g in words:
        if cur and width(cur + [g]) > max_w:
            lines.append(cur); cur = [g]
        else:
            cur.append(g)
    if cur:
        lines.append(cur)
    return lines


def text_block(text, size, max_w, weight="ExtraBold", color=WHITE, hi=GREEN, lh=1.18, align="center"):
    fnt = font(weight, size)
    lines = wrap(text, fnt, max_w)
    d0 = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    lhp = int(size * lh)
    hgt = lhp * len(lines) + int(size * 0.35)
    img = Image.new("RGBA", (max_w + 40, hgt), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        segs = []
        for gi, g in enumerate(ln):
            for pi, (w, h) in enumerate(g):
                segs.append((w, h))
            if gi < len(ln) - 1:
                segs.append((" ", False))
        lw = sum(d0.textlength(s, font=fnt) for s, _ in segs)
        x = (img.width - lw) / 2 if align == "center" else 20
        y = i * lhp
        for s, h in segs:
            d.text((x + 3, y + 4), s, font=fnt, fill=(0, 0, 0, 110))
            d.text((x, y), s, font=fnt, fill=hi if h else color)
            x += d0.textlength(s, font=fnt)
    return img


def pill_img(text, size=34, bg=GREEN, fg=NAVY):
    f = font("Bold", size)
    d0 = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    w = int(d0.textlength(text, font=f) + size * 1.6); h = int(size * 1.8)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=h // 2, fill=bg)
    d.text((w / 2, h / 2), text, font=f, fill=fg, anchor="mm")
    return im


def heart(size, color=RED):
    s = size * 4
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    r = s * 0.27
    d.ellipse((s * 0.5 - 2 * r + 4, s * 0.12, s * 0.5 + 4, s * 0.12 + 2 * r), fill=color)
    d.ellipse((s * 0.5 - 4, s * 0.12, s * 0.5 + 2 * r - 4, s * 0.12 + 2 * r), fill=color)
    d.polygon([(s * 0.5 - 2 * r + 8, s * 0.12 + r * 1.25), (s * 0.5 + 2 * r - 8, s * 0.12 + r * 1.25), (s * 0.5, s * 0.92)], fill=color)
    return im.resize((size, size), Image.LANCZOS)


def scene_card(sc):
    """Monta o bloco de texto de uma cena (RGBA, largura W)."""
    parts = []
    if sc.get("pill"):
        parts.append(("pill", pill_img(sc["pill"], 34, sc.get("pill_bg", GREEN), sc.get("pill_fg", NAVY))))
    if sc.get("big"):
        parts.append(("big", text_block(sc["big"], sc.get("big_size", 260), 900, "ExtraBold", hi=sc.get("hi", GREEN))))
    if sc.get("title"):
        parts.append(("title", text_block(sc["title"], sc.get("size", 92), 880, "ExtraBold", hi=sc.get("hi", GREEN))))
    if sc.get("text"):
        parts.append(("text", text_block(sc["text"], sc.get("size", 68), 860, "Bold", hi=sc.get("hi", GREEN), lh=1.25)))
    if sc.get("sub"):
        parts.append(("sub", text_block(sc["sub"], sc.get("sub_size", 40), 860, "Medium", color=SOFT, hi=GOLD, lh=1.3)))
    if sc.get("heart"):
        parts.append(("heart", heart(90)))
    gap = 44
    hgt = sum(p[1].height for p in parts) + gap * (len(parts) - 1)
    card = Image.new("RGBA", (W, hgt), (0, 0, 0, 0))
    y = 0
    for kind, im in parts:
        card.alpha_composite(im, ((W - im.width) // 2, y)); y += im.height + gap
    return card


def with_alpha(im, a):
    if a >= 0.999:
        return im
    im = im.copy(); al = im.getchannel("A").point(lambda v: int(v * a)); im.putalpha(al); return im


# ---------------- particulas ----------------
class Snow:
    """Brilhos dourados e brancos caindo devagar (Natal)."""
    def __init__(self, n=140, seed=7):
        rnd = random.Random(seed)
        self.p = [dict(x=rnd.uniform(0, W), y=rnd.uniform(0, H), r=rnd.uniform(2, 7), v=rnd.uniform(40, 120),
                       sway=rnd.uniform(10, 40), ph=rnd.uniform(0, 6.3), gold=rnd.random() < 0.45) for _ in range(n)]

    def draw(self, img, t):
        lay = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for q in self.p:
            y = (q["y"] + q["v"] * t) % (H + 40) - 20
            x = q["x"] + q["sway"] * math.sin(t * 1.3 + q["ph"])
            tw = 0.55 + 0.45 * math.sin(t * 4 + q["ph"] * 3)
            c = GOLD if q["gold"] else WHITE
            r = q["r"] / 2
            d.ellipse((x / 2 - r, y / 2 - r, x / 2 + r, y / 2 + r), fill=c + (int(200 * tw),))
        glow = lay.filter(ImageFilter.GaussianBlur(3))
        lay = Image.alpha_composite(glow, lay).resize((W, H), Image.BILINEAR)
        img.alpha_composite(lay)


def star_points(cx, cy, R, r, rot=-90):
    pts = []
    for i in range(10):
        ang = math.radians(rot + i * 36); rr = R if i % 2 == 0 else r
        pts.append((cx + rr * math.cos(ang), cy + rr * math.sin(ang)))
    return pts


def big_star(img, cx, cy, R, t, a=1.0):
    pulse = 1 + 0.06 * math.sin(t * 3)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.polygon(star_points(cx, cy, R * pulse * 1.25, R * pulse * 0.55), fill=GOLD + (int(170 * a),))
    glow = lay.filter(ImageFilter.GaussianBlur(28))
    d2 = ImageDraw.Draw(glow)
    d2.polygon(star_points(cx, cy, R * pulse, R * pulse * 0.42), fill=(255, 226, 140, int(255 * a)))
    img.alpha_composite(glow)


def lights_string(img, t, y0=330):
    """Varal de luzinhas piscando no topo."""
    d = ImageDraw.Draw(img)
    cols = [RED, GREEN, GOLD, WHITE]
    pts = [(x, y0 + 60 * math.sin(math.pi * x / W)) for x in range(-20, W + 40, 60)]
    d.line(pts, fill=(20, 60, 85), width=4)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    for i, (x, y) in enumerate(pts):
        on = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * 5 + i * 1.7))
        c = cols[i % 4]
        dl.ellipse((x - 11, y + 6, x + 11, y + 32), fill=c + (int(255 * on),))
    glow = lay.filter(ImageFilter.GaussianBlur(10))
    img.alpha_composite(glow); img.alpha_composite(lay)


class Fireworks:
    """Explosoes de fogos (Ano Novo), desenhadas em meia resolucao com brilho."""
    COLS = [GOLD, GREEN, WHITE, (255, 120, 90), (120, 200, 255), (255, 160, 220)]

    def __init__(self, bursts):
        self.b = []
        rnd = random.Random(11)
        for (t0, x, y, k) in bursts:
            n = int(70 * k)
            col = rnd.choice(self.COLS)
            parts = [(rnd.uniform(0, 2 * math.pi), rnd.uniform(220, 520) * k) for _ in range(n)]
            self.b.append(dict(t0=t0, x=x, y=y, parts=parts, col=col, k=k))

    def draw(self, img, t):
        lay = Image.new("RGBA", (W // 2, H // 2), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for b in self.b:
            dt = t - b["t0"]
            if dt < -0.6 or dt > 2.4:
                continue
            if dt < 0:  # rastro subindo
                f = (dt + 0.6) / 0.6
                y = H + 40 - (H + 40 - b["y"]) * ease(f)
                d.ellipse((b["x"] / 2 - 3, y / 2 - 3, b["x"] / 2 + 3, y / 2 + 3), fill=(255, 230, 180, 255))
                d.line((b["x"] / 2, y / 2, b["x"] / 2, y / 2 + 30), fill=(255, 200, 120, 120), width=2)
                continue
            fade = max(0.0, 1 - dt / 2.4) ** 1.3
            for ang, sp in b["parts"]:
                dist = sp * (1 - math.exp(-2.2 * dt)) / 2.2
                px = b["x"] + math.cos(ang) * dist
                py = b["y"] + math.sin(ang) * dist + 90 * dt * dt
                tail = max(0.0, dist - 40 * b["k"])
                tx = b["x"] + math.cos(ang) * tail; ty = b["y"] + math.sin(ang) * tail + 90 * dt * dt
                a = int(255 * fade)
                d.line((tx / 2, ty / 2, px / 2, py / 2), fill=b["col"] + (a // 2,), width=2)
                d.ellipse((px / 2 - 2, py / 2 - 2, px / 2 + 2, py / 2 + 2), fill=b["col"] + (a,))
        glow = lay.filter(ImageFilter.GaussianBlur(4))
        lay = Image.alpha_composite(glow, lay).resize((W, H), Image.BILINEAR)
        img.alpha_composite(lay)


# ---------------- roteiros ----------------
NATAL = dict(
    slug="natal-2026",
    duration=24.0,
    scenes=[
        dict(t0=0.0, t1=5.0, pill="FELIZ NATAL", title="Feliz *Natal*, Lauro de Freitas!",
             size=112, sub="Mensagens para mandar a quem você ama", sub_size=36, y=1010),
        dict(t0=5.0, t1=10.0, pill="MENSAGEM 1", text="Que o Natal encha sua casa de *paz*, sua mesa de *fartura* e seu coração de gente querida.", y=960),
        dict(t0=10.0, t1=15.0, pill="MENSAGEM 2", text="Do Centro a Vilas, de Itinga a Portão: *Feliz Natal* a cada cantinho de Lauro!", y=960),
        dict(t0=15.0, t1=20.0, pill="MENSAGEM 3", text="O melhor presente é *estar junto*. Abrace quem você ama e celebre a vida.", y=960),
        dict(t0=20.0, t1=24.0, pill="COMPARTILHE", title="Mande para quem você *ama*", size=96, heart=True,
             sub="Mais mensagens em *euamolauro.com.br*", y=1000),
    ],
)

ANONOVO = dict(
    slug="ano-novo-2027",
    duration=26.0,
    scenes=[
        dict(t0=0.0, t1=1.0, big="3", y=820),
        dict(t0=1.0, t1=2.0, big="2", y=820),
        dict(t0=2.0, t1=3.0, big="1", y=820),
        dict(t0=3.0, t1=7.5, pill="FELIZ ANO NOVO", big="*2027*", big_size=300, title="Feliz Ano Novo, Lauro!", size=84, y=840),
        dict(t0=7.5, t1=12.5, pill="MENSAGEM 1", text="Que 2027 chegue com *saúde*, *trabalho* e muitos motivos para sorrir.", y=960),
        dict(t0=12.5, t1=17.5, pill="MENSAGEM 2", text="Mar calmo, casa cheia e *sonhos realizados*. Que o novo ano seja leve para você.", y=960),
        dict(t0=17.5, t1=22.5, pill="MENSAGEM 3", text="Pule as sete ondas, faça seus pedidos e conte com a gente o *ano inteiro*.", y=960),
        dict(t0=22.5, t1=26.0, pill="COMPARTILHE", title="Mande para quem você *ama*", size=96, heart=True,
             sub="Mais mensagens em *euamolauro.com.br*", y=1000),
    ],
)


# indices das frases da narracao que cada cena cobre (na ordem das cenas)
NARR_MAP = {"natal": [[0, 1], [2], [3], [4, 5], [6, 7]],
            "anonovo": [[0], [1], [2], [3], [4], [5, 6], [7], [8, 9]]}
LEAD = 0.5   # silencio antes da 1a frase
TAIL = 2.2   # cauda depois da ultima frase


def apply_narration(theme, script, narr):
    fr = narr["frases"]; groups = NARR_MAP[theme]
    starts = [LEAD + fr[g[0]]["inicio"] for g in groups]
    starts[0] = 0.0
    end = LEAD + fr[-1]["inicio"] + fr[-1]["dur"] + TAIL
    for i, sc in enumerate(script["scenes"]):
        sc["t0"] = starts[i]
        sc["t1"] = starts[i + 1] if i + 1 < len(starts) else end
    script["duration"] = round(end, 2)
    if theme == "anonovo":
        global FW_BURSTS
        sc = script["scenes"]; b = []
        t = sc[3]["t0"]
        for dt, x, y, k in [(0, 540, 520, 1.4), (.35, 260, 700, 1.0), (.6, 820, 640, 1.0), (1.6, 380, 470, .9), (2.3, 760, 420, 1.0)]:
            b.append((t + dt, x, y, k))
        xs = [250, 830, 540, 300, 800]
        for i, s_ in enumerate(sc[4:7]):
            b.append((s_["t0"] + .4, xs[i % 5], 480, .8)); b.append((s_["t0"] + 2.4, xs[(i + 1) % 5], 500, .8))
        f = sc[7]["t0"]
        b += [(f + .1, 300, 560, 1.1), (f + .5, 800, 520, 1.1), (f + 1.7, 540, 470, 1.2)]
        FW_BURSTS[:] = b


def build_cards(script):
    for sc in script["scenes"]:
        sc["card"] = scene_card(sc)


def place(img, sc, t, quick=False):
    card = sc["card"]; t0, t1 = sc["t0"], sc["t1"]; dur = t1 - t0
    if not (t0 <= t < t1):
        return
    k = t - t0
    if sc.get("big") and not sc.get("pill"):  # contagem regressiva: zoom + fade
        s = 0.6 + 0.5 * back(k / 0.35)
        a = 1 - ease((k - (dur - 0.35)) / 0.35)
        cw, ch = int(card.width * s), int(card.height * s)
        im = with_alpha(card.resize((cw, ch), Image.LANCZOS), a)
        img.alpha_composite(im, ((W - cw) // 2, int(sc["y"] + card.height / 2 - ch / 2)))
        return
    ain = ease(k / 0.55)
    aout = 1 - ease((k - (dur - 0.45)) / 0.45) if not quick else 1
    a = min(ain, aout)
    dy = int((1 - back(k / 0.7)) * 120)
    y = sc["y"] - card.height // 2 + dy
    img.alpha_composite(with_alpha(card, a), (0, max(260, y)))


def compose(theme, script, t, bg, fx):
    img = bg.copy()
    if theme == "natal":
        fx.draw(img, t)
        lights_string(img, t)
        big_star(img, W // 2, 545, 70, t)
    else:
        fx.draw(img, t)
    for sc in script["scenes"]:
        place(img, sc, t)
    frame_chrome(img)
    return img


def still(theme, script, sc_idx, t_in, bg, fx):
    """Quadro parado de uma cena (para capa/story/feed)."""
    sc = script["scenes"][sc_idx]
    return compose(theme, script, sc["t0"] + t_in, bg, fx)


# ---------------- trilha sonora gerada (sem direitos autorais) ----------------
def bell(freq, dur, sr, amp=0.25):
    t = np.arange(int(dur * sr)) / sr
    env = np.exp(-3.2 * t)
    s = sum(a * np.sin(2 * np.pi * freq * m * t) for m, a in [(1, 1), (2.0, 0.45), (3.01, 0.22), (4.2, 0.12)])
    return amp * env * s


def pad(freqs, dur, sr, amp=0.05):
    t = np.arange(int(dur * sr)) / sr
    s = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.2 * t)) for f in freqs)
    env = np.minimum(1, t / 2) * np.minimum(1, (dur - t) / 2)
    return amp * env * s / len(freqs)


def boom(dur, sr, amp=0.35, seed=1):
    rng = np.random.default_rng(seed)
    n = int(dur * sr); t = np.arange(n) / sr
    noise = rng.standard_normal(n)
    k = int(sr / 300); noise = np.convolve(noise, np.ones(k) / k, mode="same")  # filtro passa-baixa simples
    crack = rng.standard_normal(n) * (rng.random(n) < 0.004) * np.exp(-1.5 * t)
    return amp * (noise * np.exp(-4 * t) * 3 + crack * 0.6)


def soundtrack(theme, script, path, sr=44100):
    dur = script["duration"]
    out = np.zeros(int(dur * sr) + sr)
    def add(sig, at):
        i = int(at * sr); out[i:i + len(sig)] += sig[: len(out) - i]
    if theme == "natal":
        out[: int(dur * sr)] += pad([196.0, 246.9, 293.7, 392.0], dur, sr, 0.06)
        melody = [784, 659, 587, 659, 784, 880, 784, 659, 587, 523, 587, 659, 784, 659, 587, 523]
        for i, f in enumerate(melody * 3):
            at = 0.3 + i * 0.5
            if at < dur - 1.5:
                add(bell(f, 1.6, sr, 0.10 if i % 4 else 0.14), at)
        for sc in script["scenes"][1:]:
            add(bell(1568, 2.0, sr, 0.08), sc["t0"])
    else:
        out[: int(dur * sr)] += pad([220.0, 277.2, 329.6, 440.0], dur, sr, 0.05)
        for i in range(3):
            add(bell(880, 0.6, sr, 0.18), script['scenes'][i]['t0'])
        for j, b in enumerate(FW_BURSTS):
            add(boom(1.8, sr, 0.22 * b[3], seed=j), b[0])
        melody = [659, 784, 880, 988, 880, 784, 659, 587]
        for i, f in enumerate(melody * 4):
            at = script['scenes'][3]['t0'] + 0.2 + i * 0.6
            if at < dur - 1.5:
                add(bell(f, 1.4, sr, 0.09), at)
    out = out[: int(dur * sr)]
    out = out / max(1e-6, np.max(np.abs(out))) * 0.8
    fade = int(1.2 * sr); out[-fade:] *= np.linspace(1, 0, fade)
    pcm = (out * 32767).astype(np.int16)
    stereo = np.column_stack([pcm, pcm]).ravel()
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(stereo.tobytes())


FW_BURSTS = [(3.0, 540, 520, 1.4), (3.35, 260, 700, 1.0), (3.6, 820, 640, 1.0), (4.6, 380, 470, 0.9),
             (5.3, 760, 420, 1.0), (6.2, 540, 600, 1.1), (8.0, 250, 480, 0.8), (9.6, 830, 500, 0.8),
             (11.3, 540, 430, 0.8), (13.0, 300, 520, 0.8), (14.8, 800, 450, 0.8), (16.6, 520, 500, 0.8),
             (18.2, 270, 460, 0.8), (20.0, 820, 520, 0.8), (21.8, 540, 440, 0.9), (22.6, 300, 560, 1.1),
             (23.0, 800, 520, 1.1), (24.2, 540, 470, 1.2)]


# ---------------- pecas estaticas ----------------
def story_piece(theme, script, bg, fx):
    img = still(theme, script, 0 if theme == "natal" else 3, 1.6, bg, fx)
    d = ImageDraw.Draw(img)
    f = font("Bold", 42)
    d.rounded_rectangle((180, 1430, 900, 1530), radius=50, fill=GREEN)
    d.text((540, 1480), "Toque no link e leia a matéria", font=f, fill=NAVY, anchor="mm")
    d.polygon([(510, 1565), (570, 1565), (540, 1605)], fill=WHITE)
    return img


def feed_piece(theme, script, bg_feed, fx):
    """1080x1350: titulo + as 3 mensagens resumidas."""
    global H
    Hs = H; H = 1350
    img = bg_feed.copy()
    try:
        fx.draw(img, 2.0)
    finally:
        H = Hs
    img = img.crop((0, 0, 1080, 1350)) if img.height != 1350 else img
    d = ImageDraw.Draw(img)
    msgs = [s for s in script["scenes"] if s.get("pill", "").startswith("MENSAGEM")]
    head = "Feliz *Natal*, Lauro de Freitas!" if theme == "natal" else "Feliz *2027*, Lauro de Freitas!"
    p = pill_img("MENSAGENS DE NATAL" if theme == "natal" else "MENSAGENS DE ANO NOVO", 30)
    img.alpha_composite(p, (90, 120))
    tb = text_block(head, 84, 880, "ExtraBold")
    img.alpha_composite(tb, (70, 210))
    y = 210 + tb.height + 30
    for i, m in enumerate(msgs):
        blk = text_block(m["text"], 40, 790, "Medium", color=WHITE, lh=1.3, align="left")
        box = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(box).rounded_rectangle((90, y, 990, y + blk.height + 40), radius=28, fill=(255, 255, 255, 22), outline=(146, 211, 85, 200), width=3)
        img.alpha_composite(box)
        d.text((122, y + 26), str(i + 1), font=font("ExtraBold", 44), fill=GREEN)
        img.alpha_composite(blk, (150, y + 24))
        y += blk.height + 64
    d.text((540, y + 40), "Salve e mande para quem você ama", font=font("Bold", 42), fill=GOLD, anchor="mm")
    frame_chrome_feed(img)
    return img


def frame_chrome_feed(img):
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, 16, img.height), fill=GREEN)
    lg = logo(170)
    img.alpha_composite(lg, (img.width - lg.width - 60, 60))
    fh = 92
    d.rectangle((0, img.height - fh, img.width, img.height), fill=RED)
    f = font("SemiBold", 30)
    d.text((60, img.height - fh / 2), "euamolauro.com.br", font=f, fill=WHITE, anchor="lm")
    d.text((img.width - 60, img.height - fh / 2), "@euamolauro", font=f, fill=WHITE, anchor="rm")


def save_jpg(img, path, q=90):
    img.convert("RGB").save(path, "JPEG", quality=q, optimize=True, progressive=True)


def main(theme):
    script = NATAL if theme == "natal" else ANONOVO
    out = os.path.join(ROOT, "posts", script["slug"]); os.makedirs(out, exist_ok=True)
    build_cards(script)
    bg = gradient(W, H)
    voice = None
    if "--narr" in sys.argv:
        import json
        nj = sys.argv[sys.argv.index("--narr") + 1]; voice = nj[:-5] + ".wav"
        apply_narration(theme, script, json.load(open(nj, encoding="utf-8")))
    fx = Snow() if theme == "natal" else Fireworks(FW_BURSTS)
    if "--stills" not in sys.argv:
        wav = os.path.join(out, "_trilha.wav"); soundtrack(theme, script, wav)
        if voice:
            mixed = os.path.join(out, "_mix.wav")
            d = int(LEAD * 1000)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-i", voice, "-filter_complex",
                f"[1:a]aresample=44100,pan=stereo|c0=c0|c1=c0,adelay={d}|{d},loudnorm=I=-16:TP=-1.5:LRA=11,apad[v];"
                "[v]asplit=2[v1][v2];[0:a]volume=0.55[m];"
                "[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];"
                f"[md][v2]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={script['duration']-1.2}:d=1.2,alimiter=limit=0.95[out]",
                "-map", "[out]", "-ar", "44100", mixed], check=True)
            os.replace(mixed, wav)
        mp4 = os.path.join(out, "reel.mp4")
        ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                               "-profile:v", "high", "-c:a", "aac", "-b:a", "160k", "-shortest",
                               "-movflags", "+faststart", mp4], stdin=subprocess.PIPE)
        n = int(script["duration"] * FPS)
        for i in range(n):
            ff.stdin.write(compose(theme, script, i / FPS, bg, fx).convert("RGB").tobytes())
        ff.stdin.close(); ff.wait(); os.remove(wav)
    cap_idx = 0 if theme == "natal" else 3
    save_jpg(still(theme, script, cap_idx, 1.6, bg, fx), os.path.join(out, "reel-capa.jpg"))
    save_jpg(story_piece(theme, script, bg, fx), os.path.join(out, "story.jpg"))
    save_jpg(feed_piece(theme, script, gradient(1080, 1350), fx), os.path.join(out, "feed.jpg"))
    print(out)


if __name__ == "__main__":
    main(sys.argv[1])
