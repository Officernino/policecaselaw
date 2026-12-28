// Runs only when no file matches the path exactly. Mirrors GitHub Pages URL behavior.
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    const p = url.pathname;
    const get = (path) => { const u = new URL(url); u.pathname = path; return env.ASSETS.fetch(new Request(u, req)); };
    if (p.endsWith('/')) {
      const r = await get(p + 'index.html');
      if (r.status !== 404) return r;
    } else if (!/\.[^/]*$/.test(p)) {
      const h = await get(p + '.html');
      if (h.status !== 404) return h;
      const i = await get(p + '/index.html');
      if (i.status !== 404) { url.pathname = p + '/'; return Response.redirect(url.toString(), 301); }
    }
    const nf = await get('/404.html');
    if (nf.status === 200) return new Response(nf.body, { status: 404, headers: nf.headers });
    return new Response('Not found', { status: 404 });
  },
};
