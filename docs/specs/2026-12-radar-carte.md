# Radar delle carte: quali carte entrano nel catalogo senza dipendere da una classifica
Stato: in corso (approvata il 12 dicembre 2026, D381–D382; Oscar: "il radar va fatto adesso", D384)

## Perché
Oscar, 11/12: "una volta che freeziamo il catalogo, come facciamo a capire se possono esistere altre carte che possono automaticamente passare in lista di approvazione? Dovremmo avere un database completo delle carte esistenti… e capire matchando le vendite quali possono rientrare nel criterio".

Oggi il giro delle candidate (`scripts/candidates.py`) legge ogni giorno la classifica di tcgcharts fino alla posizione 2.400 e misura le carte nuove con il D97. Vediamo quindi solo le carte che quella classifica elenca. Restano fuori:
- le carte che la classifica non elenca o mette in fondo, ma che vendono abbastanza;
- le vendite che raccogliamo già (eBay, Alt, case d'aste, mercati giapponesi) quando il titolo parla di una carta che non è nel catalogo: oggi si scartano senza contarle;
- le uscite nuove, che arrivano in classifica con qualche giorno di ritardo.

## Cosa deve fare
*Cambiato il 14/12 (D387): la fonte è la classifica oltre la posizione 2.400, non un elenco di TCGdex.*
1. **Lettura oltre la classifica**: ogni corsa del Candidate legge la classifica da 2.401 a 10.000 (con le vendite di 30 e 7 giorni per carta) e tiene le carte base inglesi, giapponesi e cinesi con almeno 5 vendite in 30 giorni che non sono né nel catalogo né in coda.
2. **Coda**: al massimo 40 carte nuove per corsa, in ordine di capitalizzazione, con lo stato "in_valutazione" e il segno `radar`.
3. **Misura**: la stessa del D97 (`card_requests.measure`), con la soglia del D382: 20 vendite PSA riconosciute in un anno, almeno 5 in un voto. Le inglesi si misurano nel Candidate, le giapponesi e cinesi con le altre giapponesi.
4. **Prova §82**: finché non è superata, una carta che passa la misura resta "pronta_radar" e non va nella lista di approvazione. Dopo segue la strada normale.
5. **Nessuna uscita** (Oscar, 12/12, D381): una carta del catalogo che scende sotto il D97 o in classifica resta nel catalogo con i suoi valori; viene semplicemente scavalcata in classifica dalle carte che salgono.
6. **Report settimanale** (issue del repository privato, lunedì): carte entrate in coda dal radar; carte vicine alla soglia (8–9 vendite); quante vendite non assegnate restano non riconosciute, divise per fonte.

## Cosa non fa
- Una carta trovata dal radar non entra mai nei valori senza passare dalla coda, dalla misura e dall'approvazione.
- Non cambia il perimetro (D365): il perimetro resta le prime 2.000 posizioni; il radar trova carte in più, il perimetro dice quali contano per la copertura.
- Non legge siti nuovi: usa la classifica che già leggiamo per le candidate e le vendite che già raccogliamo (D387).

## Prova (da registrare nel protocollo prima di contare, P12)
- **Precisione del riconoscimento**: 50 carte trovate dal radar prese a caso, e per ognuna 5 titoli, letti a mano: almeno 47 carte su 50 giuste (tutte e 5 le vendite della carta giusta e del voto giusto).
- **Niente doppioni**: nessuna carta trovata dal radar è già nel catalogo sotto un altro id (controllo automatico su nome, set e numero).
- **Confronto con la classifica**: delle carte che la classifica aggiunge in un mese, il radar ne trova almeno l'80% entro lo stesso mese.

## Finito quando
- [ ] Lettura oltre la posizione 2.400 nel Candidate (D387).
- [x] Le vendite non assegnate salvate nel repository privato, con il conto per fonte nel log (D384, 12/12).
- [ ] Prova §82 registrata (14/12) e superata.
- [ ] Le carte trovate entrano in coda con lo stato "trovata dal radar" e seguono la strada normale.
- [ ] Report settimanale nella issue del lunedì.
- [ ] `python -m pytest -q tests` verde; METHOD, DATA_SOURCES e STATUS aggiornati.

## Decisioni da Oscar
1. ~~Soglia per le carte trovate dal radar fuori dalle prime 2.000 posizioni?~~ **Deciso il 12/12 (D382)**: 20 vendite PSA in un anno.
2. ~~Le carte del catalogo che scendono sotto il D97: restano o escono?~~ **Deciso il 12/12 (D381)**: restano, vengono semplicemente scavalcate in classifica.

## Verifica (a lavoro chiuso)
