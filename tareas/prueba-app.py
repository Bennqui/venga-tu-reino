"""Prueba automática de la app en un iPhone simulado (390×844).

Abre la app en los dos caminos, recorre las pantallas principales y algunas fechas del año
(escenas de Adviento, Navidad, Cuaresma, Pascua) y FALLA si hay un error de JavaScript
o si falta algo esencial. Corre sola en GitHub con cada cambio (ver .github/workflows/prueba.yml).

Uso:  python3 tareas/prueba-app.py            (con Chrome en /usr/bin/google-chrome o el Chromium de Playwright)
"""
import asyncio, datetime, functools, http.server, os, socket, sys, threading
from playwright.async_api import async_playwright

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FALLOS = []

def servidor():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); puerto = s.getsockname()[1]; s.close()
    class Q(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    H = functools.partial(Q, directory=RAIZ)
    class S(http.server.ThreadingHTTPServer):
        def handle_error(self, *a): pass
    srv = S(('127.0.0.1', puerto), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return 'http://127.0.0.1:%d/index.html' % puerto

def falla(msg):
    FALLOS.append(msg); print('  ✗', msg)

async def debe(pg, sel, que, minimo=1):
    n = await pg.evaluate('s=>document.querySelectorAll(s).length', sel)
    if n < minimo: falla('%s: no encontré «%s»' % (que, sel))
    return n

async def clic(pg, sel, que):
    if not await pg.query_selector(sel): falla('%s: no hay «%s» para tocar' % (que, sel)); return False
    await pg.evaluate('s=>document.querySelector(s).click()', sel); await pg.wait_for_timeout(700); return True

async def pagina(b, url, modo=None, fecha=None, nuevo=False):
    ctx = await b.new_context(viewport={'width': 390, 'height': 844}, timezone_id='America/Caracas')
    pg = await ctx.new_page()
    pg.on('pageerror', lambda e: falla('error de JavaScript: %s' % e))
    if fecha: await pg.clock.install(time=datetime.datetime.fromisoformat(fecha + 'T10:00:00-04:00'))
    await pg.goto(url)
    if not nuevo:
        await pg.evaluate("m=>{localStorage.setItem('elm:bienv','1');localStorage.setItem('elm:bienv2','1');localStorage.setItem('elm:modo',JSON.stringify(m))}", modo or 'apo')
        await pg.reload()
    if fecha: await pg.clock.run_for(5000)
    await pg.wait_for_timeout(4000)
    return ctx, pg

async def main():
    url = servidor()
    async with async_playwright() as p:
        exe = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
        b = await p.chromium.launch(executable_path=exe, args=['--no-sandbox'])

        print('1. Persona nueva: bienvenida y elección de camino')
        ctx, pg = await pagina(b, url, nuevo=True)
        await debe(pg, '#bienv:not([hidden])', 'bienvenida')
        for _ in range(2): await clic(pg, '#bienv .row .btn:last-child', 'bienvenida')
        await clic(pg, '[data-d6="elige"][data-v="vyv"]', 'elegir Ven y verás')
        await debe(pg, '.vvmain', 'Hoy de Ven y verás')
        await ctx.close()

        print('2. Ven y verás')
        ctx, pg = await pagina(b, url, 'vyv')
        await debe(pg, '#tabs button', 'pestañas', 4)
        await debe(pg, '.d5g .art', 'Explora con 4 imágenes', 4)
        await debe(pg, '.aa.modo', 'píldora del camino')
        await clic(pg, '[data-d10="r"][data-v="0"]', 'Empezar el rato con Dios')
        await debe(pg, '.vvrato .vvpaso', 'los 3 pasos seguidos', 3)
        await clic(pg, '.vvrato > .btn.big', 'Amén. Terminé')
        await debe(pg, '.vvmain.ok', 'rato con Dios marcado como hecho')
        for t, extra in [('misa', '.vvparte'), ('orar', 'details.vvora'), ('apr', '.vvli')]:
            await clic(pg, '#tabs [data-v="%s"]' % t, 'pestaña ' + t); await debe(pg, extra, 'contenido de ' + t)
        await clic(pg, '#tabs [data-v="orar"]', 'Orar')
        await clic(pg, '[data-d6="vvo"][data-v="noche"]', 'Oración de la noche'); await debe(pg, 'ol.vvst li', 'pasos de la noche', 6)
        await clic(pg, '[data-d6="vvo"][data-v="ros"]', 'Rosario'); await debe(pg, '#rflow', 'Rosario guiado')
        await clic(pg, '#tabs [data-v="apr"]', 'Aprender'); await clic(pg, '[data-d6="lec"][data-v="0"]', 'lección 1'); await debe(pg, '.vvlec .vvtx', 'lección completa', 3)
        await clic(pg, '#tabs [data-v="misa"]', 'Misa'); await clic(pg, '[data-d6="vvm"][data-v="vivo"]', 'Misa paso a paso'); await debe(pg, '.mvp', 'Misa paso a paso completa', 10)
        await ctx.close()

        print('3. Apóstol')
        ctx, pg = await pagina(b, url, 'apo')
        await debe(pg, '#tabs button', 'pestañas', 5)
        n = await pg.evaluate("document.querySelectorAll('.aptoca > :not(details)').length")
        if n > 3: falla('«Te toca hoy» muestra %d cosas (máximo 3)' % n)
        await debe(pg, 'details.mashoy', 'Ver más de hoy')
        for t in ['enc', 'misa', 'orar', 'apr']:
            await clic(pg, '#tabs [data-v="%s"]' % t, 'pestaña ' + t); await debe(pg, '#main *', 'contenido de ' + t, 5)
        await clic(pg, '#tabs [data-v="hoy"]', 'Hoy')
        await clic(pg, '[data-d7="hub"][data-v="vida"]', 'Mi vida')
        for h, tools in [('vida', ['dirp', 'plan', 'ret', 'lec']), ('apos', ['apo', 'fichas', 'dir', 'charla', 'acts', 'oapo'])]:
            for tl in tools:
                await clic(pg, '[data-act="sub"][data-v="%s"]' % h, 'sección ' + h)
                await clic(pg, '[data-d7="tool"][data-v="%s:%s"]' % (h, tl), 'herramienta ' + tl)
                await debe(pg, '.aptt', 'título de ' + tl)
                await clic(pg, '[data-d7="back"]', 'volver de ' + tl)
        await clic(pg, '[data-act="sub"][data-v="med"]', 'Formación'); await debe(pg, '.rt', 'retos en Formación')
        await clic(pg, '[data-act="aa"]', 'Ajustes'); await debe(pg, '#sheet:not([hidden]) .ajtop', 'Ajustes abiertos')
        await clic(pg, '[data-act="shx"]', 'cerrar Ajustes')
        await clic(pg, '[data-d11="modo"]', 'cambiar de camino'); await debe(pg, '#ajt.on', 'aviso con Deshacer')
        await clic(pg, '[data-d11="undo"]', 'Deshacer')
        await ctx.close()

        print('4. Escenas del año')
        for f, sel in [('2026-12-01', '.corona'), ('2026-12-08', '.escena'), ('2026-12-25', '.escena'), ('2027-02-10', '.escena'), ('2027-02-19', '.escena'), ('2027-03-28', '.escena')]:
            for modo in ['apo', 'vyv']:
                ctx, pg = await pagina(b, url, modo, fecha=f)
                await debe(pg, sel, 'escena del %s (%s)' % (f, modo))
                await ctx.close()
        await b.close()
    if FALLOS:
        print('\nLA APP TIENE %d PROBLEMA(S)' % len(FALLOS)); sys.exit(1)
    print('\nTodo en orden: la app funciona en los dos caminos')

asyncio.run(main())
