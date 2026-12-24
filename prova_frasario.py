"""Prova automatica del Frasario: apre frasario.html dal disco con la rete spenta.
Uso: python3 prova_frasario.py   (serve: pip install playwright; playwright install chromium)
Copre tutti i quadri scritti, ogni combinazione di campi e versione, copia, limiti di righe,
avviso [da definire], tastiera, localStorage, esporta/importa e salvataggio bloccato."""
import itertools, json, math, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

FILE = Path(__file__).with_name('frasario.html').resolve().as_uri()
DD = '[da definire]'
MAX = 10                         # righe da 95 caratteri
esiti = []                        # (ok, descrizione)

def verifica(ok, cosa):
    esiti.append((bool(ok), cosa))
    if not ok: print('  ERRORE:', cosa)

def righe(t): return sum(max(1, math.ceil(len(x) / 95)) for x in t.split('\n'))

def avvia(p):
    try: return p.chromium.launch()
    except Exception: return p.chromium.launch(executable_path='/opt/pw-browsers/chromium')

def contesto(b, **kw):
    c = b.new_context(offline=True, permissions=['clipboard-read', 'clipboard-write'], accept_downloads=True, **kw)
    esterne = []
    def blocca(r):
        if not r.request.url.startswith(('file:', 'blob:', 'data:')): esterne.append(r.request.url); r.abort()
        else: r.continue_()
    c.route('**/*', blocca)
    return c, esterne

def pagina(c):
    pg = c.new_page(); errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(FILE); pg.wait_for_timeout(300)
    return pg, errs

def appunti(pg): return pg.evaluate('navigator.clipboard.readText()')
def gruppi(pg): return pg.eval_on_selector_all('#campi [data-c]', 'bs=>[...new Set(bs.map(b=>b.dataset.c))]')
def opzioni(pg, k): return pg.locator(f'#campi [data-c="{k}"]').count()
def tocca(pg, k, i): pg.click(f'#campi [data-c="{k}"][data-i="{i}"]')

def copia_e_attendi(pg):
    pg.evaluate("document.getElementById('esitot').textContent=''")
    pg.click('#copia'); pg.wait_for_function("document.getElementById('esitot').textContent!==''")
    return pg.inner_text('#esitot')

with sync_playwright() as p:
    b = avvia(p)

    # 1. Pagina normale, telefono
    c, esterne = contesto(b, viewport={'width': 390, 'height': 844})
    pg, errs = pagina(c)
    pg.screenshot(path='home.png')
    verifica(pg.evaluate("document.activeElement.id") == 'cerca', 'ricerca attiva all\'apertura')
    pg.fill('#cerca', 'sciatica'); verifica(pg.locator('#lista li').count() == 1, 'ricerca "sciatica" trova la lombalgia'); pg.fill('#cerca', '')
    filtri = pg.locator('#filtri button').all_inner_texts()
    for f in filtri: pg.click(f'#filtri button:text-is("{f}")')
    pg.click('#filtri button >> nth=0')
    pronti = pg.eval_on_selector_all('[data-q]', 'bs=>bs.map(b=>b.dataset.q)')
    print('quadri pronti:', len(pronti), pronti)

    n = 0; mx = 0
    for q in pronti:
        pg.goto(FILE + '#' + q); pg.wait_for_timeout(100)
        verifica(pg.is_visible('#scheda'), f'{q}: scheda aperta')
        gs = gruppi(pg)
        if 'lato' in gs:  # senza lato: avviso e primo tocco non copia
            pg.evaluate("navigator.clipboard.writeText('X')"); pg.click('#copia')
            verifica(appunti(pg) == 'X' and pg.is_visible('#avviso') and 'incompleto' in pg.inner_text('#copia'), f'{q}: senza lato il primo tocco non copia')
            if q == 'capsulite': pg.screenshot(path='avviso.png')
        for f in range(max(1, opzioni(pg, 'fase'))):
            if opzioni(pg, 'fase'): tocca(pg, 'fase', f)
            altri = [k for k in gruppi(pg) if k != 'fase']
            for combo in itertools.product(*[range(opzioni(pg, k)) for k in altri]):
                for k, i in zip(altri, combo): tocca(pg, k, i)
                t = pg.input_value('#testo')
                if DD in t:
                    verifica(pg.is_visible('#avviso') and 'att' in pg.get_attribute('#copia', 'class'), f'{q} {combo}: avviso visibile')
                    pg.evaluate("navigator.clipboard.writeText('X')"); pg.click('#copia')
                    verifica(appunti(pg) == 'X', f'{q} {combo}: primo tocco con [da definire] non copia')
                else:
                    verifica(not pg.is_visible('#avviso'), f'{q} {combo}: nessun avviso se completo')
                verifica(copia_e_attendi(pg) == 'Copiato', f'{q} {combo}: copiato')
                verifica(appunti(pg) == t, f'{q} {combo}: appunti identici al testo mostrato')
                verifica(not any(x in t for x in ('{', '}', 'undefined', 'null')), f'{q} {combo}: nessun segnaposto rimasto')
                r = righe(t); mx = max(mx, r)
                verifica(r <= MAX, f'{q} fase {f} {combo}: {r} righe (max {MAX})')
                n += 1
        st = pg.evaluate("localStorage.getItem('frasario-fisioterapia-v1')")
        verifica('Diagnosi' not in st and 'Sedute' not in st, f'{q}: il testo copiato non è salvato')
    print('combinazioni provate', n, 'righe max', mx)
    usi = json.loads(pg.evaluate("localStorage.getItem('frasario-fisioterapia-v1')"))['usi']
    verifica(len(usi) == len(pronti), f'copie ravvicinate dello stesso quadro = 1 uso ({len(usi)} usi per {len(pronti)} quadri)')
    verifica(all(set(u) == {'id', 'quadro', 'quando', 'riscritto'} for u in usi), 'un uso contiene solo id, quadro, data, riscritto')

    # 2. Testo modificato a mano, riscritto, approvazione
    pg.goto(FILE + '#capsulite'); pg.wait_for_timeout(100)
    pg.fill('#testo', 'prova a mano'); copia_e_attendi(pg)
    verifica(appunti(pg) == 'prova a mano' and 'a mano' in pg.inner_text('#nota'), 'testo modificato a mano copiato così com\'è')
    pg.click('#riscritto')
    verifica(json.loads(pg.evaluate("localStorage.getItem('frasario-fisioterapia-v1')"))['usi'][-1]['riscritto'] is True, '"riscritto da capo" salvato')
    pg.evaluate('scrollTo(0,1e6)'); pg.click('#approva')
    verifica('Bozza' in pg.inner_text('#sotto'), 'primo tocco su Approvo chiede conferma')
    pg.click('#approva'); verifica(pg.inner_text('#sotto') == 'Validato', 'secondo tocco valida')
    pg.reload(); pg.wait_for_timeout(200)
    verifica(pg.inner_text('#sotto') == 'Validato', 'validazione conservata dopo ricarica')
    pg.evaluate("""s=JSON.parse(localStorage.getItem('frasario-fisioterapia-v1'));s.validazioni['capsulite'].impronta='vecchia';localStorage.setItem('frasario-fisioterapia-v1',JSON.stringify(s))""")
    pg.reload(); pg.wait_for_timeout(200)
    verifica('Bozza' in pg.inner_text('#sotto'), 'testo cambiato -> torna in bozza')
    pg.evaluate('scrollTo(0,1e6)'); pg.click('#approva'); pg.click('#approva')
    pg.click('#approva'); verifica('Bozza' in pg.inner_text('#sotto'), 'Riporta in bozza funziona')
    pg.click('#approva'); pg.click('#approva')

    # 3. Tastiera
    pg.goto(FILE); pg.wait_for_timeout(200)
    pg.keyboard.type('capsul'); pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
    verifica(pg.is_visible('#scheda'), 'tastiera: scrivere + Invio apre il quadro')
    verifica(pg.evaluate("document.activeElement.dataset.c") == 'fase', 'tastiera: fuoco sul primo campo')
    pg.keyboard.press('ArrowRight'); pg.keyboard.press('Enter')
    verifica(pg.locator('[data-c=fase][data-i="1"][aria-pressed=true]').count() == 1, 'tastiera: frecce + Invio scelgono la fase')
    pg.keyboard.press('Control+Enter'); pg.wait_for_function("document.getElementById('esitot').textContent=='Copiato'")
    verifica(appunti(pg) == pg.input_value('#testo'), 'tastiera: Ctrl+Invio copia')
    pg.goto(FILE); pg.wait_for_timeout(200); pg.keyboard.type('distorsione'); pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
    pg.goto(FILE); pg.wait_for_timeout(200); pg.keyboard.type('gonartrosi'); pg.keyboard.press('Enter'); pg.wait_for_timeout(100)
    verifica(pg.evaluate("document.activeElement.id") == 'copia', 'tastiera: quadro senza campi, fuoco su Copia')
    pg.keyboard.press('Enter'); pg.wait_for_function("document.getElementById('esitot').textContent=='Copiato'")
    verifica(appunti(pg) == pg.input_value('#testo'), 'tastiera: cerca, Invio, Invio copia')
    pg.focus('#testo'); pg.keyboard.press('Escape'); verifica(pg.is_visible('#scheda'), 'Esc nel testo non chiude la scheda')
    pg.keyboard.press('Escape'); pg.wait_for_timeout(100)
    verifica(pg.is_visible('#home') and pg.evaluate("document.activeElement.id") == 'cerca', 'Esc torna all\'elenco con la ricerca attiva')
    pg.keyboard.press('ArrowDown'); verifica(pg.evaluate("document.activeElement.dataset.q") == pg.eval_on_selector('[data-q]', 'b=>b.dataset.q'), 'freccia giù entra nell\'elenco')

    # 4. Esporta e importa
    salvati = len(json.loads(pg.evaluate("localStorage.getItem('frasario-fisioterapia-v1')"))['usi'])
    with pg.expect_download() as d: pg.click('#esporta')
    dati = Path(d.value.path()).read_text(); exp = json.loads(dati)
    verifica(d.value.suggested_filename.startswith('frasario-dati-') and len(exp['usi']) == salvati, 'esporta: file con tutti gli usi')
    verifica('Diagnosi' not in dati, 'esporta: nessun testo nel file')
    Path('esportato_prova.json').write_text(dati)
    pg.evaluate('localStorage.clear()'); pg.reload(); pg.wait_for_timeout(200)
    verifica('Usi registrati: 0' in pg.inner_text('#conto'), 'dopo cancellazione il conteggio parte da zero')
    pg.set_input_files('#file', 'esportato_prova.json'); pg.wait_for_timeout(200)
    verifica(f'Usi registrati: {len(exp["usi"])}' in pg.inner_text('#conto') and 'Validato' in pg.inner_text('#lista'), 'importa: usi e approvazione ripristinati')
    pg.set_input_files('#file', 'esportato_prova.json'); pg.wait_for_timeout(200)
    verifica('Importati 0 usi nuovi' in pg.inner_text('#esitodati'), 'importa due volte: nessun doppione')
    Path('rotto_prova.json').write_text('{"ciao":1}')
    pg.set_input_files('#file', 'rotto_prova.json'); pg.wait_for_timeout(200)
    verifica('non riconosciuto' in pg.inner_text('#esitodati'), 'importa file sbagliato: rifiutato')
    pg.screenshot(path='home_dati.png')
    print('overflow a 390 px:', pg.evaluate('document.documentElement.scrollWidth'))
    verifica(pg.evaluate('document.documentElement.scrollWidth') <= 390, 'nessuno scorrimento orizzontale sul telefono')
    pg.goto(FILE + '#capsulite'); pg.wait_for_timeout(200)
    pg.evaluate('scrollTo(0,0)'); pg.screenshot(path='scheda_telefono.png', full_page=True)
    verifica(not errs, f'nessun errore JavaScript {errs}')
    verifica(not esterne, f'nessuna richiesta in rete {esterne}')
    c.close()

    # 5. Salvataggio bloccato dal browser
    c, esterne = contesto(b, viewport={'width': 1366, 'height': 768})
    c.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new DOMException('bloccato','SecurityError')}})")
    pg, errs = pagina(c)
    verifica(pg.is_visible('#home .archivio') and 'blocca il salvataggio' in pg.inner_text('#home .archivio'), 'bloccato: la pagina lo dice')
    pg.goto(FILE + '#capsulite'); pg.wait_for_timeout(100)
    verifica(copia_e_attendi(pg) == 'Copiato' and appunti(pg) == pg.input_value('#testo'), 'bloccato: la copia funziona')
    pg.click('#approva'); pg.click('#approva')
    verifica(pg.inner_text('#sotto') == 'Validato' and pg.is_visible('#scheda .archivio'), 'bloccato: approvazione solo in sessione, con avviso')
    pg.click('#indietro'); pg.wait_for_timeout(100)
    with pg.expect_download() as d: pg.click('#esporta')
    verifica(len(json.loads(Path(d.value.path()).read_text())['usi']) == 1, 'bloccato: esporta funziona lo stesso')
    verifica(not errs, f'bloccato: nessun errore JavaScript {errs}')
    c.close()

    # 6. Appunti moderni negati: copia di riserva
    c, esterne = contesto(b, viewport={'width': 1366, 'height': 768})
    c.add_init_script("navigator.clipboard.writeText=()=>Promise.reject(new Error('negato'))")
    pg, errs = pagina(c)
    pg.goto(FILE + '#capsulite'); pg.wait_for_timeout(100)
    verifica(copia_e_attendi(pg) == 'Copiato' and appunti(pg) == pg.input_value('#testo'), 'copia di riserva (execCommand) funziona')
    c.close()

    # 7. Schermate PC
    c, esterne = contesto(b, viewport={'width': 1366, 'height': 768}, device_scale_factor=2)
    pg, errs = pagina(c)
    pg.screenshot(path='home_pc.png')
    for q in pronti:
        pg.goto(FILE + '#' + q); pg.wait_for_timeout(200); tocca(pg, 'lato', 0) if 'lato' in gruppi(pg) else None
        pg.evaluate('scrollTo(0,0)'); pg.screenshot(path=f'pc_{q}_schermo.png')
        pg.screenshot(path=f'pc_{q}_intera.png', full_page=True)
    c.close(); b.close()

for f in ('esportato_prova.json', 'rotto_prova.json'): Path(f).unlink(missing_ok=True)
falliti = [d for ok, d in esiti if not ok]
print(f'\nverifiche: {len(esiti)}, fallite: {len(falliti)}')
for d in falliti[:30]: print(' -', d)
sys.exit(1 if falliti else 0)
