# Frasario fisioterapia

> **Solo a scopo didattico.** I testi sono generati con l'intelligenza artificiale sulla base delle fonti indicate in ogni quadro (vedi `fonti.md`). Non sono validati per l'uso clinico e non sostituiscono il giudizio del medico e del fisioterapista.

Testi pronti da copiare nella lettera per il fisioterapista, per 10 quadri ortopedici elettivi. Si cerca il quadro, si sceglie la fase con un tocco e si copia.

## Uso

Online: https://wallacezone.github.io/fkt/

Sul PC, senza internet: scarica `frasario.html` e aprilo con un doppio clic. Funziona senza internet e senza installare nulla: è un solo file.

- **Tastiera.** Scrivi per cercare, poi Invio apre il primo quadro. ← → cambiano la fase, Ctrl+Invio copia, Esc torna all'elenco.
- **Niente dati salvati.** La pagina non salva nulla, né nel browser né altrove: niente testi, niente conteggi.

## Quadri

| Distretto | Quadri |
|---|---|
| Spalla | tendinopatia di cuffia, lesione di cuffia conservativa, capsulite adesiva |
| Schiena | lombalgia e radicolopatia |
| Ginocchio | meniscopatia, gonartrosi, protesi di ginocchio |
| Anca | coxartrosi, protesi d'anca |
| Caviglia | distorsione di caviglia |

## Fonti

`fonti.md` collega ogni frase clinica alla sua fonte, con data, sezione e grado. Le frasi senza fonte sono segnate **da validare**. Le fonti compaiono nella pagina ma non entrano nel testo copiato.


## Prova automatica

```
pip install playwright && playwright install chromium
python3 prova_frasario.py
```

Apre la pagina dal disco con la rete spenta e verifica:
- ogni quadro e ogni fase, con il testo copiato identico a quello mostrato;
- il limite di righe;
- la tastiera e la copia di riserva;
- l'avvertenza didattica;
- che nel browser non resti salvato nulla.
