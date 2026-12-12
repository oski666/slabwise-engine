# Radar delle carte: quali carte entrano nel catalogo senza dipendere da una classifica
Stato: approvata (decisioni prese il 12 dicembre 2026, D381–D382); si fa dopo la beta creator (16/12)

## Perché
Oscar, 11/12: "una volta che freeziamo il catalogo, come facciamo a capire se possono esistere altre carte che possono automaticamente passare in lista di approvazione? Dovremmo avere un database completo delle carte esistenti… e capire matchando le vendite quali possono rientrare nel criterio".

Oggi il giro delle candidate (`scripts/candidates.py`) legge ogni giorno la classifica di tcgcharts fino alla posizione 2.400 e misura le carte nuove con il D97. Vediamo quindi solo le carte che quella classifica elenca. Restano fuori:
- le carte che la classifica non elenca o mette in fondo, ma che vendono abbastanza;
- le vendite che raccogliamo già (eBay, Alt, case d'aste, mercati giapponesi) quando il titolo parla di una carta che non è nel catalogo: oggi si scartano senza contarle;
- le uscite nuove, che arrivano in classifica con qualche giorno di ritardo.

## Cosa deve fare
1. **Elenco completo delle carte** (`prototype/data/universo.json`): tutte le carte di TCGdex in inglese e giapponese (nome, set, numero, rarità, anno, varianti note), più le carte della classifica che TCGdex non ha (promo, mazzi). Si aggiorna una volta a settimana; un set nuovo entra il giorno in cui TCGdex lo pubblica.
2. **Le vendite non assegnate non si buttano**: in `build_sales.py` e nelle raccolte, una vendita PSA 7–10 il cui titolo non corrisponde a una carta del catalogo va in `data/raw/radar/non_assegnate.csv` (privato) con titolo, voto, prezzo, data e fonte.
3. **Riconoscimento**: il lettore dei titoli (`slabwise/sources/auction_titles.py`) prova ogni vendita non assegnata contro l'elenco completo, con le stesse regole di oggi (numero, set, lingua, varianti, esclusioni del §73 e del §66). Una vendita riconosciuta conta per quella carta e quel voto; una ambigua (due carte possibili) non conta per nessuna.
4. **Criterio**: una carta dell'elenco che con le sole vendite riconosciute supera il D97 (10 vendite PSA in un anno, almeno 5 in un voto) entra nella coda delle candidate con lo stato "trovata dal radar". Fuori dalle prime 2.000 posizioni della classifica la soglia è più alta: 20 vendite PSA in un anno (Oscar, 12/12, D382). Da lì segue la strada di tutte: misura, controllo dei titoli (D258), controlli del motore (D157), approvazione. Se la classifica di tcgcharts ha la carta, le sue vendite servono a confermare.
5. **Nessuna uscita** (Oscar, 12/12, D381): una carta del catalogo che scende sotto il D97 o in classifica resta nel catalogo con i suoi valori; viene semplicemente scavalcata in classifica dalle carte che salgono.
6. **Report settimanale** (issue del repository privato, lunedì): carte entrate in coda dal radar; carte vicine alla soglia (8–9 vendite); quante vendite non assegnate restano non riconosciute, divise per fonte.

## Cosa non fa
- Una carta trovata dal radar non entra mai nei valori senza passare dalla coda, dalla misura e dall'approvazione.
- Non cambia il perimetro (D365): il perimetro resta le prime 2.000 posizioni; il radar trova carte in più, il perimetro dice quali contano per la copertura.
- Non legge siti nuovi: usa le vendite che già raccogliamo e TCGdex (già in DATA_SOURCES).

## Prova (da registrare nel protocollo prima di contare, P12)
- **Precisione del riconoscimento**: 50 carte trovate dal radar prese a caso, e per ognuna 5 titoli, letti a mano: almeno 47 carte su 50 giuste (tutte e 5 le vendite della carta giusta e del voto giusto).
- **Niente doppioni**: nessuna carta trovata dal radar è già nel catalogo sotto un altro id (controllo automatico su nome, set e numero).
- **Confronto con la classifica**: delle carte che la classifica aggiunge in un mese, il radar ne trova almeno l'80% entro lo stesso mese.

## Finito quando
- [ ] `universo.json` con tutte le carte inglesi e giapponesi di TCGdex, aggiornato ogni settimana.
- [ ] Le vendite non assegnate salvate nel repository privato, con il conto per fonte nel log.
- [ ] Prova registrata e superata.
- [ ] Le carte trovate entrano in coda con lo stato "trovata dal radar" e seguono la strada normale.
- [ ] Report settimanale nella issue del lunedì.
- [ ] `python -m pytest -q tests` verde; METHOD, DATA_SOURCES e STATUS aggiornati.

## Decisioni da Oscar
1. ~~Soglia per le carte trovate dal radar fuori dalle prime 2.000 posizioni?~~ **Deciso il 12/12 (D382)**: 20 vendite PSA in un anno.
2. ~~Le carte del catalogo che scendono sotto il D97: restano o escono?~~ **Deciso il 12/12 (D381)**: restano, vengono semplicemente scavalcate in classifica.

## Verifica (a lavoro chiuso)
