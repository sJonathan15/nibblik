// node docs/fuente/demo.mjs <carpeta de cuadros>  (necesita playwright)
import { chromium } from 'playwright';
import { fileURLToPath } from 'node:url';
const salida = process.argv[2], url = new URL('demo.html', import.meta.url).href;
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1200, height: 720 } });
for (let f = 0; f < 72; f++) { await p.goto(`${url}?f=${f}`); await p.screenshot({ path: `${salida}/${String(f).padStart(3, '0')}.png` }); }
await b.close();
