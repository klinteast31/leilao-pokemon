"""Gera as imagens do catálogo (12 cartas por imagem, 1080x1350) a partir da loja.

Uso: python3 tools/catalog_images.py overrides.json saida/ [max]
overrides.json = o campo "cards" de /api/cards/ (vendidas e preços editados).
"""
import json, re, sys, math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
W, H = 1080, 1350
BG1, BG2 = (44, 22, 89), (23, 10, 51)
PINK, PINK2, INK, MUTE = (255, 95, 168), (255, 161, 207), (251, 244, 255), (198, 181, 230)
COND = {'MINT': (63, 230, 224), 'NM': (47, 209, 124), 'SP': (79, 179, 255),
        'MP': (247, 200, 58), 'HP': (255, 154, 60), 'D': (255, 92, 108)}
LANG = {'Inglês': 'EN', 'Japonês': 'JP', 'Português': 'PT'}
P = '/usr/share/fonts/truetype/google-fonts/'
I = '/usr/share/fonts/opentype/inter/'
F = lambda f, s: ImageFont.truetype(f, s)
TITLE, NAME, PRICE = F(P + 'Poppins-Bold.ttf', 46), F(I + 'InterDisplay-Bold.otf', 23), F(P + 'Poppins-Bold.ttf', 27)
SUB, SMALL, BADGE = F(I + 'Inter-Medium.otf', 21), F(I + 'Inter-Medium.otf', 17), F(I + 'Inter-ExtraBold.otf', 17)
FOOT = F(I + 'Inter-Medium.otf', 20)

def num(p): return int(re.sub(r'\D', '', p or '') or 0)

def cond_color(c):
    k = re.sub(r'[+\-].*|/.*', '', c)
    return COND.get(k, MUTE)

def rounded(im, r):
    s = 4
    m = Image.new('L', (im.width * s, im.height * s), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), r * s, fill=255)
    im = im.convert('RGBA'); im.putalpha(m.resize(im.size, Image.LANCZOS)); return im

def pill(d, xy, text, font, fill, color, pad=(12, 5)):
    x, y = xy
    l, t, r, b = d.textbbox((0, 0), text, font=font)
    w, h = r - l + pad[0] * 2, b - t + pad[1] * 2
    d.rounded_rectangle((x, y, x + w, y + h), 9, fill=fill)
    d.text((x + pad[0] - l, y + pad[1] - t), text, font=font, fill=color)
    return w, h

def fit(d, text, font, maxw):
    if d.textlength(text, font=font) <= maxw: return text
    while text and d.textlength(text + '…', font=font) > maxw: text = text[:-1]
    return text.rstrip() + '…'

def background(page, pages, logo, title):
    im = Image.new('RGB', (W, H))
    top = Image.linear_gradient('L').resize((W, H))
    im = Image.composite(Image.new('RGB', (W, H), BG2), Image.new('RGB', (W, H), BG1), top)
    glow = Image.new('L', (W // 4, H // 4), 0)
    ImageDraw.Draw(glow).ellipse((W // 8 - 110, -60, W // 8 + 110, 90), fill=90)
    glow = glow.filter(ImageFilter.GaussianBlur(30)).resize((W, H), Image.BILINEAR)
    im = Image.composite(Image.new('RGB', (W, H), PINK), im, glow)
    d = ImageDraw.Draw(im)
    lg = logo.resize((int(logo.width * 64 / logo.height), 64), Image.LANCZOS)
    im.paste(lg, ((W - lg.width) // 2, 22), lg)
    tw = d.textlength(title, font=TITLE)
    d.text(((W - tw) / 2, 88), title, font=TITLE, fill=PINK2)
    sub = 'Cartas vintage à pronta entrega'
    d.text(((W - d.textlength(sub, font=SUB)) / 2, 146), sub, font=SUB, fill=MUTE)
    pg = f'{page}/{pages}'
    d.text((W - 40 - d.textlength(pg, font=FOOT), 40), pg, font=FOOT, fill=MUTE)
    d.line((40, H - 70, W - 40, H - 70), fill=(255, 95, 168, 90), width=2)
    d.text((40, H - 52), 'theexfactory.vercel.app', font=FOOT, fill=INK)
    wa = 'WhatsApp (11) 99507-3010'
    d.text((W - 40 - d.textlength(wa, font=FOOT), H - 52), wa, font=FOOT, fill=INK)
    return im

def cell(im, c, x, y, cw, ph):
    d = ImageDraw.Draw(im)
    src = ROOT / c['thumb'].replace('/thumb/', '/img/')
    if c['thumb'] and src.exists():
        photo = ImageOps.fit(ImageOps.exif_transpose(Image.open(src)).convert('RGB'), (cw, ph), Image.LANCZOS, centering=(0.5, 0.45))
    else:
        photo = Image.new('RGB', (cw, ph), (52, 32, 107))
        ImageDraw.Draw(photo).text((cw / 2, ph / 2), 'Foto em breve', font=SMALL, fill=MUTE, anchor='mm')
    ring = rounded(Image.new('RGB', (cw + 4, ph + 4), PINK), 14)
    im.paste(ring, (x - 2, y - 2), ring)
    ph_r = rounded(photo, 12); im.paste(ph_r, (x, y), ph_r)
    d = ImageDraw.Draw(im)
    cc = cond_color(c['cond'])
    l, t, r, b = d.textbbox((0, 0), c['cond'], font=BADGE); bh = b - t + 10
    pill(d, (x + 8, y + ph - bh - 8), c['cond'], BADGE, cc, (23, 10, 51), pad=(9, 5))
    lg = LANG.get(c['lang'], '')
    if lg:
        tw = d.textlength(lg, font=BADGE)
        pill(d, (x + cw - tw - 18 - 8, y + 8), lg, BADGE, (23, 10, 51), INK, pad=(9, 5))
    ty = y + ph + 10
    d.text((x, ty), fit(d, c['name'], NAME, cw), font=NAME, fill=INK)
    meta = c['set'] + (' · ' + ', '.join(c['tags']) if c.get('tags') else '')
    d.text((x, ty + 30), fit(d, meta, SMALL, cw), font=SMALL, fill=MUTE)
    d.text((x, ty + 53), c['price'], font=PRICE, fill=PINK)

def main():
    ov = json.load(open(sys.argv[1])); out = Path(sys.argv[2]); mx = int(sys.argv[3]) if len(sys.argv) > 3 else 500
    out.mkdir(parents=True, exist_ok=True)
    cards = []
    for c in json.load(open(ROOT / 'stock.json')):
        e = ov.get(c['id'], {})
        if e.get('sold'): continue
        c = {**c, **{k: e[k] for k in ('name', 'set', 'cond', 'price') if e.get(k)}}
        if num(c['price']) < mx: cards.append(c)
    cards.sort(key=lambda c: (-num(c['price']), c['name']))
    per, cols, rows = 12, 4, 3
    pages = math.ceil(len(cards) / per)
    sizes = [min(per, len(cards) - i * per) for i in range(pages)]
    logo = Image.open(ROOT / 'logo.png').convert('RGBA')
    gap, gy, tx = 20, 24, 92
    cw = (W - 2 * 40 - (cols - 1) * gap) // cols
    top, bottom = 194, H - 88
    ph = (bottom - top - rows * tx - (rows - 1) * gy) // rows
    x0 = (W - cols * cw - (cols - 1) * gap) // 2
    i = 0
    for p, n in enumerate(sizes, 1):
        im = background(p, pages, logo, f'Abaixo de R$ {mx}')
        chunk = cards[i:i + n]; i += n
        nr = math.ceil(n / cols)
        y0 = top + (rows - nr) * (ph + tx + gy) // 2
        for r in range(nr):
            row = chunk[r * cols:(r + 1) * cols]
            off = x0 + (cols - len(row)) * (cw + gap) // 2
            for k, c in enumerate(row):
                cell(im, c, off + k * (cw + gap), y0 + r * (ph + tx + gy), cw, ph)
        im.save(out / f'Catalogo abaixo de 500 - {p} de {pages}.jpg', quality=90)
    print(len(cards), 'cartas em', pages, 'imagens', sizes)

main()
