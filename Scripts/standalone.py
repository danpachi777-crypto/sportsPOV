#!/usr/bin/env python3
"""Bundle Web into one self-contained HTML file. Requires Python 3 and esbuild.

Run python3 Scripts/standalone.py from the project directory. The generated
file opens directly from disk. Its runtime uses only browser APIs and inline
assets, and no service worker, web server, or browser flags are needed.
"""
import argparse
import base64
import gzip
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


PROJECT = Path(__file__).resolve().parents[1]
ASSETS = (
    'Data/camera.bin',
    'Data/squad.bin',
    'Data/stadium.bin',
    'Data/squad_ball.png',
    'Data/squad_boot.png',
    'Data/squad_cloth.png',
    'Data/squad_kit.png',
    'Data/squad_skin.png',
    'Data/stadium_fans.png',
    'Data/stadium_led.png',
    'Data/stadium_paint.png',
    'Data/stadium_turf.png',
    'Mix.wav',
)
MIME = {'.bin': 'application/octet-stream', '.png': 'image/png', '.wav': 'audio/wav'}
CHUNK = 96 * 1024
CSP = """<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data: blob:; media-src blob:; connect-src blob:; worker-src blob:; font-src data:; base-uri 'none'; form-action 'none'">"""

# Execute in a private scope before the player's first static initialization.
# Inert script blocks prevent the JS parser from compiling the encoded assets.
# Each block is discarded as soon as the stream consumes its bytes.
LOADER = r"""
await (async (files) => {
  const payload = document.getElementById('film-payload');
  const label = document.getElementById('loadtext');
  const fill = document.getElementById('loadfill');
  const percent = document.getElementById('loadpercent');
  const links = new Map();
  const release = () => {
    for (const url of links.values()) URL.revokeObjectURL(url);
    links.clear();
  };
  function show(n) {
    if (fill) fill.style.width = n + '%';
    if (percent) percent.textContent = n + '%';
  }
  function decode(s) {
    if (typeof Uint8Array.fromBase64 === 'function') return Uint8Array.fromBase64(s);
    const raw = atob(s);
    const bytes = new Uint8Array(raw.length);
    for (let i = 0; i < raw.length; ++i) bytes[i] = raw.charCodeAt(i);
    return bytes;
  }
  try {
    if (!window.DecompressionStream) throw new Error('gzip unsupported');
    if (label) label.textContent = 'データを展開中';
    show(0);
    const total = files.reduce((sum, f) => sum + f[4], 0);
    let loaded = 0, lastYield = performance.now();
    for (const [path, type, nbytes, gzip, chunks] of files) {
      let remaining = chunks;
      let data = new ReadableStream({
        async pull(out) {
          const node = payload.firstElementChild;
          if (!node) throw new Error('Incomplete payload for ' + path);
          const block = decode(node.textContent);
          node.remove();
          node.textContent = '';
          out.enqueue(block);
          if (--remaining === 0) out.close();
          show(Math.floor(100 * (++loaded) / total));
          if (performance.now() - lastYield > 16 && !document.hidden) {
            await new Promise(done => setTimeout(done, 0));
            lastYield = performance.now();
          }
        }
      });
      if (gzip) data = data.pipeThrough(new DecompressionStream('gzip'));
      const blob = await new Response(data, {headers:{'Content-Type':type}}).blob();
      if (blob.size !== nbytes) throw new Error('Size mismatch for ' + path);
      links.set(path, URL.createObjectURL(blob));
    }
    payload.remove();
    window.filmURL = name => {
      const url = links.get(String(name).replace(/^(?:\.\/|\/)/, ''));
      if (!url) throw new Error('Unknown bundled asset ' + name);
      return url;
    };
    window.addEventListener('pagehide', e => { if (!e.persisted) release(); });
    if (label) label.textContent = 'スタジアムを準備中';
    show(0);
  } catch (error) {
    release();
    payload.remove();
    document.body.dataset.state = 'error';
    const text = window.DecompressionStream ?
      'ファイルを展開できませんでした。保存したHTMLを開き直してください。' :
      'このブラウザでは展開できません。新しいSafari、Chrome、Firefoxで開いてください。';
    const errorPanel = document.getElementById('error');
    if (errorPanel) {
      const loading = document.getElementById('loading');
      if (loading) loading.hidden = true;
      const hint = errorPanel.querySelector('p');
      if (hint) hint.textContent = text;
      const retry = document.getElementById('retry');
      if (retry) retry.addEventListener('click', () => location.reload());
      errorPanel.hidden = false;
    } else if (label) label.textContent = text;
    else document.body.append(document.createTextNode(text));
    if (percent) percent.textContent = '';
    throw error;
  }
})(__EMBEDDED_FILES__);
"""


def bundle(web, esbuild):
    if not esbuild:
        local = PROJECT / 'node_modules/.bin/esbuild'
        esbuild = str(local) if local.exists() else shutil.which('esbuild')
    if not esbuild:
        raise SystemExit('Install esbuild locally or supply --esbuild PATH.')
    command = [
        str(esbuild), 'player.js', '--bundle', '--format=esm', '--target=es2020',
        '--platform=browser', '--charset=utf8', '--minify', '--legal-comments=inline',
    ]
    js = subprocess.check_output(command, cwd=web).decode('utf-8')
    if re.search(r'</script\b', js, re.I):
        raise ValueError('Bundle contains an unescaped script terminator.')
    return js


def shell(web):
    html = (web / 'index.html').read_text(encoding='utf-8')
    css = (web / 'style.css').read_text(encoding='utf-8')
    license_text = (web / 'vendor/THREE-LICENSE.txt').read_text(encoding='utf-8')
    if '</style' in css.lower() or '-->' in license_text:
        raise ValueError('Invalid inline style or license terminator.')
    link = r"""<link\b[^>]*\bhref\s*=\s*['"](?:\./)?style\.css['"][^>]*>"""
    script = r"""<script\b[^>]*\bsrc\s*=\s*['"](?:\./)?player\.js['"][^>]*>\s*</script\s*>"""
    def replace(pattern, value):
        nonlocal html
        html, count = re.subn(pattern, lambda m: value, html, flags=re.I)
        if count != 1:
            raise ValueError(f'Expected one occurrence of {pattern} in index.html, got {count}')
    replace(link, '<style>\n' + css + '\n</style>')
    replace(script, '')
    replace(r'<head\s*>', '<head>\n' + CSP)
    if re.search(r'<script\b[^>]*\bsrc\s*=|<link\b[^>]*\brel\s*=\s*["\'](?:modulepreload|preload|stylesheet)["\']', html, re.I):
        raise ValueError('Unresolved dependency in index.html')
    parts = re.split(r'</body\s*>', html, flags=re.I)
    if len(parts) != 2:
        raise ValueError('Missing closing body tag')
    return parts[0] + '\n<!--\nthree.js\n' + license_text.rstrip() + '\n-->\n', '</body>' + parts[1]


def write_asset(out, web, name):
    path = web / name
    raw = path.read_bytes()
    source_size = len(raw)
    if not source_size:
        raise ValueError(f'Empty asset {name}')
    compressed = gzip.compress(raw, compresslevel=6, mtime=0)
    # Leave high-entropy textures as raw PNG when there is no worthwhile saving.
    pack = len(compressed) < source_size * .99
    data = compressed if pack else raw
    del raw, compressed
    count = 0
    for start in range(0, len(data), CHUNK):
        out.write(b'<script type="application/octet-stream">')
        out.write(base64.b64encode(data[start:start+CHUNK]))
        out.write(b'</script>\n')
        count += 1
    print(f'{name:28} {source_size:>10,}  {len(data):>10,}  {"gzip" if pack else "raw"}')
    return [name, MIME[path.suffix], source_size, int(pack), count]


def build(web, target, esbuild):
    prefix, suffix = shell(web)
    js = bundle(web, esbuild)
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.film-', delete=False) as out:
        temp = Path(out.name)
    try:
        with temp.open('wb') as out:
            out.write(prefix.encode('utf-8'))
            out.write(b'<div hidden id="film-payload">\n')
            manifest = [write_asset(out, web, name) for name in ASSETS]
            out.write(b'</div>\n<script type="module">\n')
            loader = LOADER.replace('__EMBEDDED_FILES__', json.dumps(manifest, separators=(',', ':')))
            out.write(loader.encode('utf-8'))
            out.write(js.encode('utf-8'))
            out.write(b'\n</script>\n')
            out.write(suffix.encode('utf-8'))
        temp.chmod(0o644)
        temp.replace(target)
    finally:
        temp.unlink(missing_ok=True)
    print(f'Wrote {target} ({target.stat().st_size / 1e6:.2f} MB, {len(manifest)} embedded assets)')


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('--web', type=Path, default=PROJECT / 'Web')
    args.add_argument('--output', type=Path, default=PROJECT / 'Delivery/Goal_Three.html')
    args.add_argument('--esbuild', type=Path)
    cfg = args.parse_args()
    build(cfg.web.resolve(), cfg.output.resolve(), cfg.esbuild.resolve() if cfg.esbuild else None)


if __name__ == '__main__':
    main()
