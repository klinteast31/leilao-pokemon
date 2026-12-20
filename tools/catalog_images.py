"""Gera as imagens do catálogo (6 cartas por imagem, 1080x1350) a partir da loja.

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
TITLE, NAME, PRICE = F(P + 'Poppins-Bold.ttf', 54), F(I + 'InterDisplay-Bold.otf', 28), F(P + 'Poppins-Bold.ttf', 34)
SUB, SMALL, BADGE = F(I + 'Inter-Medium.otf', 24), F(I + 'Inter-Medium.otf', 20), F(I + 'Inter-ExtraBold.otf', 21)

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
    lg = logo.resize((int(logo.width * 84 / logo.height), 84), Image.LANCZOS)
    im.paste(lg, ((W - lg.width) // 2, 28), lg)
    tw = d.textlength(title, font=TITLE)
    d.text(((W - tw) / 2, 112), title, font=TITLE, fill=PINK2)
    sub = 'Cartas vintage à pronta entrega'
    d.text(((W - d.textlength(sub, font=SUB)) / 2, 184), sub, font=SUB, fill=MUTE)
    pg = f'{page}/{pages}'
    d.text((W - 48 - d.textlength(pg, font=SMALL), 48), pg, font=SMALL, fill=MUTE)
    d.line((48, H - 78, W - 48, H - 78), fill=(255, 95, 168, 90), width=2)
    d.text((48, H - 60), 'theexfactory.vercel.app', font=SMALL, fill=INK)
    wa = 'WhatsApp (11) 99507-3010'
    d.text((W - 48 - d.textlength(wa, font=SMALL), H - 60), wa, font=SMALL, fill=INK)
    return im

def cell(im, c, x, y, cw, ph):
    d = ImageDraw.Draw(im)
    src = ROOT / c['thumb'].replace('/thumb/', '/img/')
    if c['thumb'] and src.exists():
        photo = ImageOps.fit(ImageOps.exif_transpose(Image.open(src)).convert('RGB'), (cw, ph), Image.LANCZOS, centering=(0.5, 0.45))
    else:
        photo = Image.new('RGB', (cw, ph), (52, 32, 107))
        ImageDraw.Draw(photo).text((cw / 2, ph / 2), 'Foto em breve', font=SMALL, fill=MUTE, anchor='mm')
    ring = Image.new('RGB', (cw + 6, ph + 6), PINK)
    im.paste(rounded(ring, 18), (x - 3, y - 3), rounded(ring, 18))
    ph_r = rounded(photo, 16); im.paste(ph_r, (x, y), ph_r)
    d = ImageDraw.Draw(im)
    cc = cond_color(c['cond'])
    l, t, r, b = d.textbbox((0, 0), c['cond'], font=BADGE); bh = b - t + 10
    pill(d, (x + 10, y + ph - bh - 10), c['cond'], BADGE, cc, (23, 10, 51))
    lg = LANG.get(c['lang'], '')
    if lg:
        tw = d.textlength(lg, font=BADGE)
        pill(d, (x + cw - tw - 24 - 10, y + 10), lg, BADGE, (23, 10, 51), INK)
    ty = y + ph + 14
    d.text((x, ty), fit(d, c['name'], NAME, cw), font=NAME, fill=INK)
    meta = c['set'] + (' · ' + ', '.join(c['tags']) if c.get('tags') else '')
    d.text((x, ty + 40), fit(d, meta, SMALL, cw), font=SMALL, fill=MUTE)
    d.text((x, ty + 68), c['price'], font=PRICE, fill=PINK)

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
    per = 6; pages = math.ceil(len(cards) / per)
    sizes = [len(cards) // pages + (1 if i < len(cards) % pages else 0) for i in range(pages)]
    logo = Image.open(ROOT / 'logo.png').convert('RGBA')
    cw, gap, ph = 304, 36, 360
    x0 = (W - 3 * cw - 2 * gap) // 2
    rows_y = [244, 244 + ph + 124 + 30]
    i = 0
    for p, n in enumerate(sizes, 1):
        im = background(p, pages, logo, f'Abaixo de R$ {mx}')
        chunk = cards[i:i + n]; i += n
        for r in range(2):
            row = chunk[r * 3:r * 3 + 3]
            off = x0 + (3 - len(row)) * (cw + gap) // 2
            for k, c in enumerate(row):
                cell(im, c, off + k * (cw + gap), rows_y[r], cw, ph)
        im.save(out / f'Catalogo abaixo de 500 - {p} de {pages}.jpg', quality=90)
    print(len(cards), 'cartas em', pages, 'imagens', sizes)

main()
