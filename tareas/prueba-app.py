"""Prueba automática de la app en un iPhone simulado (390×844).

Abre la app, recorre todas sus páginas y algunas fechas del año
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
        await pg.evaluate("m=>{localStorage.setItem('elm:bienv','1');localStorage.setItem('elm:bienv2','1')}", modo or 'apo')
        await pg.reload()
    if fecha: await pg.clock.run_for(5000)
    await pg.wait_for_timeout(4000)
    return ctx, pg

async def main():
    url = servidor()
    async with async_playwright() as p:
        exe = '/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None
        b = await p.chromium.launch(executable_path=exe, args=['--no-sandbox'])

        print('1. Persona nueva: bienvenida')
        ctx, pg = await pagina(b, url, nuevo=True)
        await debe(pg, '#bienv:not([hidden])', 'bienvenida')
        for _ in range(3): await clic(pg, '#bienv .row .btn:last-child', 'bienvenida')
        if await pg.evaluate("!document.querySelector('#bienv').hidden"): falla('la bienvenida no se cierra con «Empezar»')
        await debe(pg, '#tabs button', 'pestañas', 5)
        y = await pg.evaluate("document.querySelector('.vvmain .btn.big').getBoundingClientRect().bottom")
        if y > 770: falla('«Rezar hoy» no se ve sin bajar (%d px)' % y)
        await ctx.close()

        print('2. Hoy')
        ctx, pg = await pagina(b, url)
        await clic(pg, '[data-d15="min"]', 'un minuto'); await debe(pg, '.vvpaso', 'un minuto con Dios', 3)
        await clic(pg, '[data-d15="minx"]', 'salir del minuto')
        await clic(pg, '[data-d10="r"][data-v="0"]', 'Rezar hoy'); await debe(pg, '.vvrato .vvpaso', 'los 3 pasos seguidos', 3)
        await clic(pg, '.vvrato > .btn.big', 'Amén. Terminé'); await debe(pg, '.vvmain.ok', 'marcado como hecho')
        if await pg.evaluate("document.querySelectorAll('.aptoca > :not(details)').length") > 1: falla('Hoy muestra más de un aviso')
        await debe(pg, 'details.uprof .in h2', 'Profundizar en Hoy', 2)

        print('3. Todas las páginas, con «Volver»')
        T = {'misa': ['vivo', 'prep', 'partes', 'chu', 'gestos', 'prac'], 'orar': ['ado', 'sil', 'fie', 'int', 'ora', 'hor', 'seo'],
             'apr': ['con', 'cat', 'anio', 'euc', 'glos', 'ens'], 'enc': ['martes', 'vivo', 'conoce', 'p-equipo', 'p-vida', 'p-form', 'p-apos', 'p-acom']}
        for t, L in T.items():
            for s in L:
                await clic(pg, '#tabs [data-v="%s"]' % t, 'pestaña ' + t)
                base = await pg.evaluate("document.querySelector('#main').innerText.slice(0,200)")
                await clic(pg, '#main [data-v="%s"][data-act="sub"], #main [data-s="%s"]' % (s, s), t + ' › ' + s)
                await debe(pg, '#main [data-d15="back"]', 'botón Volver en %s › %s' % (t, s))
                if await pg.evaluate("document.querySelector('#main').innerText.length") < 250: falla('%s › %s está casi vacía' % (t, s))
                if t == 'misa' and s == 'vivo':
                    await debe(pg, '.mvp .upos', 'posturas de la Misa', 15)
                    if await pg.evaluate("document.querySelectorAll('.uv a').length"): falla('hay enlaces en la Misa en vivo')
                    if await pg.evaluate("document.documentElement.dataset.theme") != 'dark': falla('la Misa en vivo no está oscura')
                if t == 'misa' and s == 'partes': await debe(pg, '.uig', 'número de la IGMR en cada parte', 25)
                await clic(pg, '#main [data-d15="back"]', 'volver')
                if await pg.evaluate("document.querySelector('#main').innerText.slice(0,200)") != base: falla('«Volver» desde %s › %s no regresa al inicio' % (t, s))
        if await pg.evaluate("document.documentElement.dataset.theme") == 'dark': falla('la app se quedó oscura al salir de la Misa')

        print('4. Puertas del Regnum Christi')
        for d, L in [('vida', ['vida:plan', 'vida:ret', 'vida:lec']), ('form', ['vida:est']), ('apos', ['apos:fam', 'apos:apo', 'apos:charla', 'apos:acts', 'apos:oapo']), ('acom', ['vida:dirp', 'vida:resp', 'apos:fichas', 'apos:dir'])]:
            await clic(pg, '#tabs [data-v="enc"]', 'Encuentro'); await clic(pg, '[data-v="p-%s"]' % d, 'puerta ' + d)
            for tl in L:
                await clic(pg, '[data-d7="tool"][data-v="%s"]' % tl, 'herramienta ' + tl); await debe(pg, '.aptt', 'título de ' + tl)
                if await pg.evaluate("document.querySelector('.utool').innerText.length") < 40: falla('herramienta vacía: ' + tl)
                await clic(pg, '[data-d15="back"]', 'volver de ' + tl); await debe(pg, '[data-d7="tool"]', 'puerta ' + d)

        print('5. Orar, Aprender, Ajustes y buscador')
        await clic(pg, '#tabs [data-v="orar"]', 'Orar'); await debe(pg, 'details.vvora', 'oraciones básicas', 7)
        await clic(pg, '[data-d6="vvo"][data-v="noche"]', 'Noche'); await debe(pg, 'ol.vvst li', 'pasos de la noche', 6)
        await clic(pg, '[data-d6="vvo"][data-v="ros"]', 'Rosario'); await debe(pg, '#rflow', 'Rosario guiado')
        await clic(pg, '[data-d6="vvo"][data-v="bas"]', 'Oraciones'); await debe(pg, 'details.vvora', 'vuelve a las oraciones', 7)
        await clic(pg, '#tabs [data-v="apr"]', 'Aprender'); await clic(pg, '[data-d6="lec"][data-v="0"]', 'lección 1'); await debe(pg, '.vvlec .vvtx', 'lección completa', 3)
        await clic(pg, '[data-act="aa"]', 'Ajustes'); await debe(pg, '#sheet:not([hidden]) .ajtop', 'Ajustes abiertos')
        await clic(pg, '#sheet [data-d15="ir"]', 'datos del equipo desde Ajustes'); await debe(pg, 'details.equipo[open] #eq-n', 'datos de mi equipo')
        for q, sel in [('Ángelus', '#main details[open]'), ('gestos', '.aptt'), ('direccion espiritual', '.utool')]:
            await clic(pg, '[data-d11="bq"]', 'Buscar'); await pg.fill('#bqi', q); await pg.wait_for_timeout(300)
            await clic(pg, '[data-d3="bqgo"]', 'resultado de «%s»' % q); await debe(pg, sel, 'destino de «%s»' % q)
        t = await pg.evaluate("document.body.innerText")
        await ctx.close()

        print('6. Escenas y días especiales')
        for f, sel in [('2026-12-01', '.corona'), ('2026-12-08', '.escena'), ('2026-12-20', '.utemp'), ('2026-12-24', '.utemp'), ('2026-12-25', '.escena'), ('2027-01-06', '.utemp'), ('2027-02-10', '.escena'), ('2027-02-19', '.escena'), ('2027-03-28', '.escena')]:
            ctx, pg = await pagina(b, url, fecha=f); await debe(pg, sel, 'lo propio del %s' % f); await debe(pg, '.vvmain', 'Rezar hoy el %s' % f); await ctx.close()
        await b.close()
    if FALLOS:
        print('\nLA APP TIENE %d PROBLEMA(S)' % len(FALLOS)); sys.exit(1)
    print('\nTodo en orden: la app funciona')

asyncio.run(main())
