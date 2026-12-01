"""Descarga de Wikimedia Commons las pinturas de las lecciones de «Ven y verás» (tareas/lecciones.json)
y guarda en assets/lec/<clave>-t.webp una versión liviana (720×600, recortada en el punto de interés).
Lo ejecuta el workflow «Imágenes de las lecciones» de GitHub (allí sí hay internet)."""
import io, json, os, time, urllib.parse, urllib.request
from PIL import Image
UA = 'VengaTuReinoApp/1.0 (https://github.com/Bennqui/venga-tu-reino; app personal sin fines de lucro)'
cfg = json.load(open('tareas/lecciones.json', encoding='utf-8'))
os.makedirs('assets/lec', exist_ok=True)
def get(url):
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=90) as r: return r.read()
        except Exception as e: err = e; time.sleep(3 + 4 * i)
    raise err
fallos = 0
for k, c in cfg.items():
    dest = f'assets/lec/{k}-t.webp'
    try:
        data = get('https://commons.wikimedia.org/wiki/Special:FilePath/' + urllib.parse.quote(c['archivo']) + '?width=1600')
        im = Image.open(io.BytesIO(data)).convert('RGB'); w, h = im.size; A = 720 / 600
        if w / h > A: cw, ch = round(h * A), h
        else: cw, ch = w, round(w / A)
        x = round(min(max(c['fx'] * w - cw / 2, 0), w - cw)); y = round(min(max(c['fy'] * h - ch / 2, 0), h - ch))
        im = im.crop((x, y, x + cw, y + ch)).resize((720, 600), Image.LANCZOS)
        q = 76
        while True:
            im.save(dest, 'WEBP', quality=q, method=6)
            if os.path.getsize(dest) < 110 * 1024 or q <= 60: break
            q -= 6
        print('imagen:', k, os.path.getsize(dest) // 1024, 'KB')
    except Exception as e:
        fallos += 1; print('FALLÓ', k, e)
json.dump({k: c['credito'] for k, c in cfg.items()}, open('assets/lec/creditos.json', 'w', encoding='utf-8'), ensure_ascii=False)
if fallos: raise SystemExit(f'{fallos} imágenes no se pudieron bajar')
