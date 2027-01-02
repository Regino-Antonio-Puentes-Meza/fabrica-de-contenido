// Pinta fotos de los muñecos con el navegador de este ordenador (Edge, Chrome o Chromium), sin ventana.
//   node motor/munecos/estudio/pinta.mjs <encargo.mjs> <carpeta de modelos> <carpeta de fotos> [filtro]
// El encargo exporta `fotos`, la lista de lo que hay que pintar (estudio.js, `foto`; con `fn: 'mide'`, lo que cuesta), y `laminas`: páginas que
// se fotografían enteras ({ nombre, pagina, ancho, alto? }; ven las fotos en /fotos/). Con `raiz`, su carpeta, sirve lo suyo en /paginas/, y ahí
// puede haber una escena de verdad: `escenas`, [{ nombre, pagina, ancho, alto, ts: [segundos] }], cada instante una foto con el motor de ahora.
import { spawn } from 'node:child_process'; import { createServer } from 'node:http'; import { existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { dirname, extname, join, normalize, resolve } from 'node:path'; import { fileURLToPath, pathToFileURL } from 'node:url';
const MOTOR = resolve(dirname(fileURLToPath(import.meta.url)), '..', '..'), [encargo, modelos, salida, filtro] = process.argv.slice(2), t0 = Date.now(), seg = () => `${((Date.now() - t0) / 1000).toFixed(1)} s`;
const NAV = [process.env.NAVEGADOR, 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', 'C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium'].find((x) => x && existsSync(x));
if (encargo === '--navegador') { console.log(NAV || ''); process.exit(NAV ? 0 : 1); }      // solo se pregunta si lo hay (munecos.py)
if (!encargo || !modelos || !salida) { console.log('node motor/munecos/estudio/pinta.mjs <encargo.mjs> <carpeta de modelos> <carpeta de fotos> [filtro]'); process.exit(2); }
if (!NAV) { console.log('FALLA no hay navegador: di dónde está en la variable NAVEGADOR'); process.exit(1); }
const TIPO = { '.html': 'text/html', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.css': 'text/css', '.woff2': 'font/woff2', '.jpg': 'image/jpeg', '.png': 'image/png' }; mkdirSync(salida, { recursive: true });
const E = await import(pathToFileURL(resolve(encargo)).href), paginas = E.raiz ? resolve(E.raiz) : null;
const srv = createServer((q, s) => { const u = new URL(q.url, 'http://x'), p = normalize(decodeURIComponent(u.pathname)).replace(/\\/g, '/');
  if (q.method === 'POST') { const b = []; q.on('data', (x) => b.push(x)); q.on('end', () => { writeFileSync(join(salida, u.searchParams.get('n').replace(/[^\w.-]/g, '_')), Buffer.concat(b)); s.end('ok'); }); return; }
  const m = /\/motor\/munecos\/([a-z0-9_-]+\.(?:json|bin))$/.exec(p), f = m ? join(resolve(modelos), m[1]) : p.startsWith('/fotos/') ? join(resolve(salida), p.slice(7)) : p.startsWith('/paginas/') && paginas ? (existsSync(join(paginas, p.slice(9))) || !p.includes('/motor/') ? join(paginas, p.slice(9)) : join(MOTOR, p.split('/motor/').pop())) : join(MOTOR, p);
  try { const d = readFileSync(f); s.writeHead(200, { 'Content-Type': TIPO[extname(f)] || 'application/octet-stream', 'Cache-Control': 'no-store' }); s.end(d); } catch { s.writeHead(404); s.end(); } });
await new Promise((ok) => srv.listen(0, '127.0.0.1', ok)); const BASE = `http://127.0.0.1:${srv.address().port}`, perfil = mkdtempSync(join(tmpdir(), 'munecos-')); let nav, ws, mal = 0;
const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));
// en una VPS no hay tarjeta: Chrome solo dibuja por software si se le permite, y dentro del servicio del panel no puede encerrarse (como en los renders de
// HyperFrames). La única página que abre es la nuestra, de este mismo ordenador
const EN_LINUX = process.platform === 'linux' ? ['--enable-unsafe-swiftshader', '--no-sandbox'] : [];
// una foto que no responde (con varios navegadores a la vez, una tarjeta integrada se queda sin memoria) avisa, no se queda esperando
const conTope = (p, s, que) => { let r; return Promise.race([p, new Promise((_, no) => { r = setTimeout(() => no(new Error(`${que}: sin respuesta en ${s} s`)), s * 1000); })]).finally(() => clearTimeout(r)); };
try {
  nav = spawn(NAV, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${perfil}`, '--no-first-run', '--disable-extensions', '--hide-scrollbars', '--ignore-gpu-blocklist', '--window-size=1280,900', ...EN_LINUX, ...(process.env.NAVEGADOR_ARGS || '').split(' ').filter(Boolean), 'about:blank'], { stdio: ['ignore', 'ignore', 'pipe'] });
  const puerto = await new Promise((ok, no) => { let e = ''; const t = setTimeout(() => no(new Error('el navegador no arranca: ' + e.slice(-300))), 20000); nav.stderr.on('data', (d) => { e += d; const m = /ws:\/\/127\.0\.0\.1:(\d+)/.exec(e); if (m) { clearTimeout(t); ok(m[1]); } }); });
  let pag; for (let i = 0; i < 40 && !pag; i++) { pag = (await (await fetch(`http://127.0.0.1:${puerto}/json`)).json()).find((x) => x.type === 'page'); if (!pag) await espera(150); }
  ws = new WebSocket(pag.webSocketDebuggerUrl); await new Promise((ok) => { ws.onopen = ok; }); let id = 0; const pend = new Map();
  ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.id) { pend.get(d.id)?.(d); pend.delete(d.id); return; } if (d.method === 'Runtime.exceptionThrown') { mal = 1; console.log('EXCEPCIÓN', (d.params.exceptionDetails.exception?.description || d.params.exceptionDetails.text).slice(0, 900)); } if (d.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(d.params.type)) console.log(d.params.type, d.params.args.map((a) => a.value || a.description).join(' ').slice(0, 1400)); };
  const cdp = (method, params = {}) => new Promise((ok) => { const n = ++id; pend.set(n, ok); ws.send(JSON.stringify({ id: n, method, params })); });
  const ev = async (x) => { const q = await cdp('Runtime.evaluate', { expression: x, awaitPromise: true, returnByValue: true }); if (q.result.exceptionDetails) throw new Error((q.result.exceptionDetails.exception?.description || q.result.exceptionDetails.text).slice(0, 900)); return q.result.result.value; };
  await cdp('Runtime.enable'); await cdp('Page.enable'); const quiero = (l) => (l || []).filter((x) => !filtro || new RegExp(filtro).test(x.nombre)), fotos = quiero(E.fotos);
  if (fotos.length) {
    await cdp('Page.navigate', { url: BASE + '/munecos/estudio/estudio.html' }); for (let i = 0; i < 150 && !mal && !(await ev('!!window.listo')); i++) await espera(100); if (mal) throw new Error('el estudio no arranca'); console.log(await ev('window.gpu'), `(${seg()})`);
    let primera = true; for (const f of fotos) { await conTope(ev(`${f.fn || 'foto'}(${JSON.stringify(f)})`), primera || f.fn === 'mide' ? 90 : 30, f.nombre); primera = false; } console.log(fotos.length, 'fotos', `(${seg()})`);
  }
  for (const l of quiero(E.escenas)) {
    await cdp('Emulation.setDeviceMetricsOverride', { width: l.ancho, height: l.alto, deviceScaleFactor: 1, mobile: false }); await cdp('Page.navigate', { url: BASE + l.pagina }); await espera(250); for (let i = 0; i < 300 && !mal && !(await ev('!!(window.__corto && (window.__corto.montado || window.__corto.errores.length))')); i++) await espera(100); if (mal) throw new Error(l.nombre + ': la escena no se monta');
    await ev(`document.querySelector('[data-composition-id]').style.cssText += ';width:${l.ancho}px;height:${l.alto}px'`);      // en el vídeo se lo pone HyperFrames
    for (const t of l.ts) { await conTope(ev(`(async () => { __corto.render(${t}); await new Promise((ok) => requestAnimationFrame(() => requestAnimationFrame(ok))); })()`), 30, l.nombre); const q = await cdp('Page.captureScreenshot', { format: 'jpeg', quality: 90 }); writeFileSync(join(salida, `${l.nombre}-${String(t).replace('.', '_')}.jpg`), Buffer.from(q.result.data, 'base64')); } console.log('escena', l.nombre, l.ts.length, 'fotos', l.mide ? JSON.stringify(await ev(`__corto.medir(${l.mide})`)) : '', `(${seg()})`);
  }
  for (const l of quiero(E.laminas)) {                       // sin `alto`, lo que mida la página
    const mide = (h) => cdp('Emulation.setDeviceMetricsOverride', { width: l.ancho, height: h, deviceScaleFactor: l.escala || 1, mobile: false }); await mide(l.alto || 1200); await cdp('Page.navigate', { url: BASE + l.pagina }); await espera(250); for (let i = 0; i < 80 && !(await ev('!!window.listo')); i++) await espera(50);
    await ev(`(async () => { await document.fonts.ready; await Promise.all([...document.images].map((i) => i.decode().catch(() => {}))); })()`); const rotas = await ev('[...document.images].filter((i) => !i.naturalWidth).map((i) => i.src).join()'); if (rotas) { mal = 1; console.log('FALTAN', rotas); } if (!l.alto) { await mide(await ev('Math.ceil(document.body.getBoundingClientRect().height)')); await espera(200); }
    const q = await cdp('Page.captureScreenshot', { format: l.nombre.endsWith('.jpg') ? 'jpeg' : 'png', quality: 92, captureBeyondViewport: false }); writeFileSync(join(salida, l.nombre), Buffer.from(q.result.data, 'base64')); console.log('lámina', l.nombre); }
} catch (e) { mal = 1; console.log('FALLA', e.message); }
finally { try { ws?.close(); } catch {} nav?.kill(); srv.close(); srv.closeAllConnections?.(); await espera(500); try { rmSync(perfil, { recursive: true, force: true, maxRetries: 6, retryDelay: 300 }); } catch {} }
process.exit(mal);
