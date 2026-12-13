// Edições do admin sobre as cartas (preço, nome, coleção, condição, vendida).
// GET: público (a loja aplica as edições) + diz se quem pede é admin. POST: só admin.
import { list, put, del } from '@vercel/blob';
import crypto from 'node:crypto';

const PREFIX = 'edits/overrides';
const FIELDS = ['name', 'set', 'cond', 'price'];
const token = p => crypto.createHash('sha256').update('leilao-adm:' + p).digest('hex');
function isAdmin(req) {
  const pass = process.env.ADMIN_PASSWORD || '';
  const m = (req.headers.cookie || '').match(/(?:^|;\s*)adm=([^;]+)/);
  return !!pass && !!m && m[1] === token(pass);
}
async function current() {
  const { blobs } = await list({ prefix: PREFIX, limit: 100 });
  blobs.sort((a, b) => new Date(b.uploadedAt) - new Date(a.uploadedAt));
  if (!blobs.length) return { data: {}, blobs };
  const r = await fetch(blobs[0].url, { cache: 'no-store' });
  return { data: r.ok ? await r.json() : {}, blobs };
}

export default async function handler(req, res) {
  res.setHeader('Cache-Control', 'no-store');
  try {
    if (req.method === 'GET') {
      const { data } = await current();
      return res.status(200).json({ cards: data, admin: isAdmin(req) });
    }
    if (req.method === 'POST') {
      if (!isAdmin(req)) return res.status(401).json({ error: 'Faça login como admin.' });
      let body = req.body;
      if (typeof body === 'string') body = JSON.parse(body || '{}');
      const id = String(body?.id || '');
      if (!/^[a-z0-9-]{1,60}$/.test(id)) return res.status(400).json({ error: 'Carta inválida.' });
      const patch = body.patch || {};
      const { data, blobs } = await current();
      const rec = { ...(data[id] || {}) };
      for (const f of FIELDS) if (f in patch) {
        const v = patch[f] == null ? '' : String(patch[f]).trim().slice(0, 90);
        if (v) rec[f] = v; else delete rec[f];
      }
      if ('sold' in patch) { if (patch.sold) rec.sold = true; else delete rec.sold; }
      if (Object.keys(rec).length) data[id] = rec; else delete data[id];
      await put(PREFIX + '.json', JSON.stringify(data), { access: 'public', addRandomSuffix: true, contentType: 'application/json' });
      if (blobs.length) await del(blobs.map(b => b.url)).catch(() => {});
      return res.status(200).json({ cards: data, admin: true });
    }
    res.setHeader('Allow', 'GET, POST');
    return res.status(405).json({ error: 'Método não permitido.' });
  } catch (e) {
    return res.status(500).json({ error: 'Falha ao acessar o armazenamento.' });
  }
}
