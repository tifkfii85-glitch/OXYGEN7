// Verifies the real WebGL vendor and renderer inside headless Chromium.
// Fails if REQUIRE_GPU=true and Chromium falls back to SwiftShader/llvmpipe.
import {spawnSync} from 'child_process';

const gl = process.env.GL || 'swangle';
const exe = process.env.BROWSER_EXE || 'google-chrome';
const requireGpu = process.env.REQUIRE_GPU === 'true';

const html = `<!doctype html><html><body><script>
  const c = document.createElement('canvas');
  const g = c.getContext('webgl2') || c.getContext('webgl');
  if (!g) { console.log('WEBGL_INFO=' + JSON.stringify({error: 'No WebGL context'})); }
  else {
    const ext = g.getExtension('WEBGL_debug_renderer_info');
    const info = {
      vendor: ext ? g.getParameter(ext.UNMASKED_VENDOR_WEBGL) : g.getParameter(g.VENDOR),
      renderer: ext ? g.getParameter(ext.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER),
      version: g.getParameter(g.VERSION),
      glBackend: ${JSON.stringify(gl)},
    };
    console.log('WEBGL_INFO=' + JSON.stringify(info));
  }
</script></body></html>`;

const url = 'data:text/html;base64,' + Buffer.from(html).toString('base64');
const args = ['--headless=new', '--no-sandbox', '--enable-webgl', '--ignore-gpu-blocklist', '--enable-logging=stderr', '--v=0', '--dump-dom'];
if (gl === 'swangle') args.push('--use-gl=angle', '--use-angle=swiftshader-webgl', '--enable-unsafe-swiftshader');
else if (gl === 'angle') args.push('--use-gl=angle');
else if (gl === 'egl') args.push('--use-gl=egl');
else if (gl === 'vulkan') args.push('--use-gl=angle', '--use-angle=vulkan', '--enable-features=Vulkan');
args.push(url);

const res = spawnSync(exe, args, {encoding: 'utf8', timeout: 20000});
const match = (res.stderr || '').match(/WEBGL_INFO=(\{.*\})/);
if (!match) {
  console.error('Could not read WEBGL_INFO from Chromium stderr.');
  if (requireGpu) process.exit(1);
  process.exit(0);
}
const info = JSON.parse(match[1]);
console.log(JSON.stringify(info, null, 2));
const isSoftware = /swiftshader|llvmpipe|software|subzero/i.test(info.renderer || '');
console.log(`GPU accelerated: ${!isSoftware}`);
if (requireGpu && isSoftware) {
  console.error('ERROR: Chromium fell back to software rendering:', info.renderer);
  process.exit(1);
}
