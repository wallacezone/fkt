"""Prova automatica del Frasario: apre frasario.html dal disco con la rete spenta.
Uso: python3 prova_frasario.py   (serve: pip install playwright; playwright install chromium)
Copre tutti i quadri, ogni fase, copia identica al testo mostrato, limite di righe, tastiera,
copia di riserva, avvertenza didattica, e verifica che la pagina non salvi nulla nel browser."""
import math, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

FILE = Path(__file__).with_name('frasario.html').resolve().as_uri()
MAX = 10                          # righe da 95 caratteri
esiti = []

def verifica(ok, cosa):
    esiti.append((bool(ok), cosa))
    if not ok: print('  ERRORE:', cosa)

def righe(t): return sum(max(1, math.ceil(len(x) / 95)) for x in t.split('\n'))

def avvia(p):
    try: return p.chromium.launch()
    except Exception: return p.chromium.launch(executable_path='/opt/pw-browsers/chromium')

def contesto(b, **kw):
    c = b.new_context(offline=True, permissions=['clipboard-read', 'clipboard-write'], **kw)
    esterne = []
    def blocca(r):
        if not r.request.url.startswith(('file:', 'data:')): esterne.append(r.request.url); r.abort()
        else: r.continue_()
    c.route('**/*', blocca)
    return c, esterne

def pagina(c):
    pg = c.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(FILE); pg.wait_for_timeout(300)
    return pg, errs

def appunti(pg): return pg.evaluate('navigator.clipboard.readText()')
def fasi(pg): return pg.locator('#campi [data-c=fase]').count()

def copia_e_attendi(pg):
    pg.evaluate("document.getElementById('esitot').textContent=''")
    pg.click('#copia'); pg.wait_for_function("document.getElementById('esitot').textContent!==''")
    return pg.inner_text('#esitot')

with sync_playwright() as p:
    b = avvia(p)

    # 1. Tutti i quadri e tutte le fasi, telefono
    c, esterne = contesto(b, viewport={'width': 390, 'height': 844})
    # dati di una versione precedente: devono sparire
    c.add_init_script("if(!sessionStorage.x){sessionStorage.x=1;localStorage.setItem('frasario-fisioterapia-v1','{\"usi\":[1]}')}")
    pg, errs = pagina(c)
    verifica(pg.evaluate("document.activeElement.id") == 'cerca', 'ricerca attiva all\'apertura')
    verifica(pg.is_visible('#avvertenza') and 'Solo a scopo didattico' in pg.inner_text('#avvertenza'), 'avvertenza didattica visibile')
    verifica(not any(x in pg.inner_text('body') for x in ('Bozza', 'Validato', 'Usi registrati', 'Esporta')), 'niente bozza, approvazione, conteggio, esporta')
    pg.fill('#cerca', 'sciatica'); verifica(pg.locator('#lista li').count() == 1, 'ricerca "sciatica" trova la lombalgia'); pg.fill('#cerca', '')
    pronti = pg.eval_on_selector_all('[data-q]', 'bs=>bs.map(b=>b.dataset.q)')
    print('quadri:', len(pronti))
    n = mx = 0
    for q in pronti:
        pg.goto(FILE + '#' + q); pg.wait_for_timeout(100)
        verifica(pg.is_visible('#scheda') and pg.is_visible('#avvertenza'), f'{q}: scheda e avvertenza')
        for f in range(max(1, fasi(pg))):
            if fasi(pg): pg.click(f'#campi [data-c=fase][data-i="{f}"]')
            t = pg.input_value('#testo')
            verifica(copia_e_attendi(pg) == 'Copiato' and appunti(pg) == t, f'{q} fase {f}: copiato identico')
            verifica(t.endswith('Associare: terapie fisiche.') and 'Precauzioni' not in t, f'{q} fase {f}: finisce con terapie fisiche, senza precauzioni')
            verifica(not any(x in t for x in ('{', '}', 'undefined', 'null')), f'{q} fase {f}: nessun segnaposto')
            r = righe(t); mx = max(mx, r); verifica(r <= MAX, f'{q} fase {f}: {r} righe (max {MAX})')
            n += 1
    print('testi provati', n, 'righe max', mx)
    verifica(pg.evaluate('localStorage.length') == 0, 'nulla salvato nel browser (anche i vecchi dati cancellati)')

    # 2. Testo modificato a mano
    pg.goto(FILE + '#capsulite'); pg.wait_for_timeout(100)
    pg.fill('#testo', 'prova a mano'); copia_e_attendi(pg)
    verifica(appunti(pg) == 'prova a mano' and 'a mano' in pg.inner_text('#nota'), 'testo modificato a mano copiato così com\'è')

    # 3. Tastiera
    pg.goto(FILE); pg.wait_for_timeout(200)
    pg.keyboard.type('capsul'); pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
    verifica(pg.is_visible('#scheda') and pg.evaluate("document.activeElement.dataset.c") == 'fase', 'scrivere + Invio apre il quadro, fuoco sulla fase')
    pg.keyboard.press('ArrowRight'); pg.keyboard.press('Enter')
    verifica(pg.locator('[data-c=fase][data-i="1"][aria-pressed=true]').count() == 1, 'frecce + Invio scelgono la fase')
    pg.keyboard.press('Control+Enter'); pg.wait_for_function("document.getElementById('esitot').textContent=='Copiato'")
    verifica(appunti(pg) == pg.input_value('#testo'), 'Ctrl+Invio copia')
    pg.goto(FILE); pg.wait_for_timeout(200); pg.keyboard.type('gonartrosi'); pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
    verifica(pg.evaluate("document.activeElement.id") == 'copia', 'quadro senza fasi: fuoco su Copia')
    pg.keyboard.press('Enter'); pg.wait_for_function("document.getElementById('esitot').textContent=='Copiato'")
    verifica(appunti(pg) == pg.input_value('#testo'), 'cerca, Invio, Invio copia')
    pg.focus('#testo'); pg.keyboard.press('Escape'); verifica(pg.is_visible('#scheda'), 'Esc nel testo non chiude la scheda')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    verifica(pg.is_visible('#home') and pg.evaluate("document.activeElement.id") == 'cerca', 'Esc torna all\'elenco con la ricerca attiva')
    pg.keyboard.press('ArrowDown'); verifica(pg.evaluate("document.activeElement.dataset.q") == pg.eval_on_selector('[data-q]', 'b=>b.dataset.q'), 'freccia giù entra nell\'elenco')
    verifica(pg.evaluate('document.documentElement.scrollWidth') <= 390, 'nessuno scorrimento orizzontale sul telefono')
    verifica(not errs, f'nessun errore JavaScript {errs}')
    verifica(not esterne, f'nessuna richiesta in rete {esterne}')
    c.close()

    # 4. Browser che blocca localStorage: la pagina funziona lo stesso
    c, esterne = contesto(b, viewport={'width': 1366, 'height': 768})
    c.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('bloccato','SecurityError')}})")
    pg, errs = pagina(c)
    pg.goto(FILE + '#capsulite'); pg.wait_for_timeout(100)
    verifica(copia_e_attendi(pg) == 'Copiato' and not errs, 'localStorage bloccato: la copia funziona, nessun errore')
    c.close()

    # 5. Appunti moderni negati: copia di riserva
    c, esterne = contesto(b, viewport={'width': 1366, 'height': 768})
    c.add_init_script("navigator.clipboard.writeText=()=>Promise.reject(new Error('negato'))")
    pg, errs = pagina(c)
    pg.goto(FILE + '#capsulite'); pg.wait_for_timeout(100)
    verifica(copia_e_attendi(pg) == 'Copiato' and appunti(pg) == pg.input_value('#testo'), 'copia di riserva (execCommand) funziona')
    c.close()

    # 6. Schermate PC
    c, esterne = contesto(b, viewport={'width': 1366, 'height': 768}, device_scale_factor=2)
    pg, errs = pagina(c)
    pg.screenshot(path='home_pc.png')
    for q in pronti:
        pg.goto(FILE + '#' + q); pg.wait_for_timeout(200); pg.evaluate('scrollTo(0,0)')
        pg.screenshot(path=f'pc_{q}_schermo.png')
    c.close(); b.close()

falliti = [d for ok, d in esiti if not ok]
print(f'\nverifiche: {len(esiti)}, fallite: {len(falliti)}')
for d in falliti[:30]: print(' -', d)
sys.exit(1 if falliti else 0)
