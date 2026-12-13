// Protege a área /admin com senha. A senha fica na variável de ambiente ADMIN_PASSWORD da Vercel.
export const config = { matcher: ['/admin', '/admin/:path*', '/login', '/login/', '/sair', '/sair/'] };

async function token(pass) {
  const d = await crypto.subtle.digest('SHA-256', new TextEncoder().encode('leilao-adm:' + pass));
  return [...new Uint8Array(d)].map(b => b.toString(16).padStart(2, '0')).join('');
}
const cookieOf = (req, name) => {
  const m = (req.headers.get('cookie') || '').match(new RegExp('(?:^|;\\s*)' + name + '=([^;]+)'));
  return m ? m[1] : '';
};
const go = (req, path, extra = {}) => new Response(null, { status: 303, headers: { Location: new URL(path, req.url).toString(), 'Cache-Control': 'no-store', ...extra } });

export default async function middleware(req) {
  const url = new URL(req.url);
  const p = url.pathname.replace(/\/$/, '') || '/';
  const pass = process.env.ADMIN_PASSWORD || '';

  if (p === '/sair') return go(req, '/', { 'Set-Cookie': 'adm=; Path=/; Max-Age=0; HttpOnly; Secure; SameSite=Lax' });

  if (p === '/login') {
    if (req.method === 'POST') {
      const form = await req.formData().catch(() => null);
      const typed = form ? String(form.get('senha') || '') : '';
      if (pass && typed === pass) {
        return go(req, '/admin/', { 'Set-Cookie': `adm=${await token(pass)}; Path=/; Max-Age=2592000; HttpOnly; Secure; SameSite=Lax` });
      }
      return go(req, '/login/?erro=1');
    }
    return; // mostra a página de login
  }

  // fotos e vídeos ficam públicos para a loja
  if (/\/(img|thumb)\//.test(url.pathname)) return;

  if (pass && cookieOf(req, 'adm') === await token(pass)) return;
  return go(req, '/login/');
}
