"""Gera stock.json (dados públicos da loja) a partir dos catálogos do admin.
Só entram nome, coleção, condição, idioma, lance e fotos. Preço da Liga e legendas ficam só no admin."""
import json, re, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
JP = {'拡張パック': 'Expansion Pack', 'ホロンの幻影': 'Holon Phantoms'}
LANG = {'🇺🇸': 'Inglês', '🇯🇵': 'Japonês', '🇧🇷': 'Português'}
out = []
for cat in json.load(open(root / 'admin/catalogs.json')):
    for l in json.load(open(root / 'admin' / cat['slug'] / 'lots.json')):
        parts = [p.strip() for p in l['title'].split('·')]
        name, rest = parts[0], parts[1:]
        tags = [p for p in rest if p.lower() in ('reverse', '1ª edição', '1a edição')]
        sets = [p for p in rest if p not in tags]
        col = JP.get(sets[0], sets[0]) if sets else 'Outras'
        if col.lower().replace(' ', '') == 'prerelease': col, tags = 'Gym Heroes', tags + ['Pre-release']
        out.append({
            'id': f"{cat['slug']}-{l['n']}",
            'name': name, 'set': col, 'tags': tags,
            'cond': l['cond'], 'lang': LANG.get(l['flag'], ''), 'flag': l['flag'],
            'price': l['lance'],
            'thumb': f"admin/{cat['slug']}/thumb/{l['thumb']}" if l['thumb'] else '',
            'media': [f"admin/{cat['slug']}/img/{f}" for f in l['f']],
        })
for p in json.load(open(root / 'admin/produtos.json')):
    f = p.get('f', [])
    out.append({**{k: p[k] for k in ('id', 'name', 'set', 'tags', 'cond', 'flag', 'price')},
                'lang': LANG.get(p['flag'], ''),
                'thumb': f"admin/produtos/thumb/{f[0]}" if f else '',
                'media': [f"admin/produtos/img/{x}" for x in f]})
json.dump(out, open(root / 'stock.json', 'w'), ensure_ascii=False, indent=0)
print(len(out), 'cartas;', len({c['set'] for c in out}), 'coleções')
