import math, itertools
from pathlib import Path
from playwright.sync_api import sync_playwright
MOCK="""window.__s={};window.claude={use:async()=>({doc:p=>({set:async v=>{__s[p]={...v}},update:async v=>{Object.assign(__s[p],v)}}),collection:c=>({get:async()=>({docs:[]})})})};"""
with sync_playwright() as p:
    b=p.chromium.launch(); c=b.new_context(viewport={'width':390,'height':844},permissions=['clipboard-read','clipboard-write'])
    pg=c.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e))); pg.add_init_script(MOCK)
    pg.goto(Path('frasario.html').resolve().as_uri()); pg.wait_for_timeout(500)
    pg.screenshot(path='home.png')
    pg.fill('#cerca','calcif'); print('ricerca',pg.locator('#lista li').count()); pg.fill('#cerca','')
    for f in pg.locator('#filtri button').all_inner_texts():
        pg.click(f'#filtri button:text-is("{f}")'); print(f,pg.locator('#lista li').count(),end='; ')
    pg.click('#filtri button >> nth=0'); pg.click('[data-q]')
    # senza lato: primo tocco non copia
    pg.evaluate("navigator.clipboard.writeText('X')"); pg.click('#copia')
    print('\nsenza lato, appunti:',pg.evaluate("navigator.clipboard.readText()"),'|',pg.inner_text('#avviso'),'|',pg.inner_text('#copia'))
    pg.screenshot(path='avviso.png')
    n=0;bad=0;mx={'0':0,'1':0}
    def opts(k): return pg.locator(f'[data-c="{k}"]').count()
    for f in range(3):
        pg.click(f'[data-c=fase][data-i="{f}"]')
        for l,ca,o,s,v in itertools.product(range(2),range(opts('carico')),range(max(1,opts('onde'))),range(4),'01'):
            pg.click(f'[data-c=lato][data-i="{l}"]');pg.click(f'[data-c=carico][data-i="{ca}"]')
            if opts('onde'): pg.click(f'[data-c=onde][data-i="{o}"]')
            pg.click(f'[data-c=sedute][data-i="{s}"]');pg.click(f'[data-v="{v}"]')
            t=pg.input_value('#testo'); dd='[da definire]' in t
            if dd: assert pg.is_visible('#avviso'); pg.click('#copia')
            else: assert not pg.is_visible('#avviso')
            pg.click('#copia'); pg.wait_for_function("document.getElementById('esitot').textContent=='Copiato'")
            n+=1; bad+=pg.evaluate("navigator.clipboard.readText()")!=t or '{' in t or 'undefined' in t
            r=sum(math.ceil(len(x)/95) for x in t.split('\n'));
            if r>(3 if v=='0' else 10): print('LUNGO',f,v,r,len(t),[len(x) for x in t.split('\n')])
            mx[v]=max(mx[v],r)
    print('combinazioni',n,'errate',bad,'righe max',mx,'usi',pg.evaluate("Object.keys(__s).length"))
    pg.fill('#testo','prova a mano'); pg.click('#copia'); pg.wait_for_timeout(100); print(pg.evaluate("navigator.clipboard.readText()"),pg.inner_text('#nota'))
    pg.click('#riscritto'); pg.evaluate('scrollTo(0,1e6)'); pg.click('#approva'); pg.click('#approva'); pg.wait_for_timeout(100); print(pg.evaluate("__s"),pg.inner_text('#sotto'))
    pg.click('#approva'); pg.wait_for_timeout(100); print(pg.inner_text('#sotto'))
    pg.click('[data-c=fase][data-i="0"]');pg.click('[data-c=lato][data-i="0"]')
    pg.evaluate("scrollTo(0,0)");pg.screenshot(path='scheda.png')
    pg.click('[data-v="1"]');pg.evaluate("document.getElementById('versioni').scrollIntoView()");pg.screenshot(path='completa.png')
    print('overflow',pg.evaluate("document.documentElement.scrollWidth"),errs)
    pg.click('#indietro'); pg.wait_for_timeout(200); print(pg.is_visible('#home'))
