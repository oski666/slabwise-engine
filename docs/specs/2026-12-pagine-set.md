# Pagine dei set rifatte
Stato: fatta (15 dicembre 2026); tabella come vista principale, griglia a un tocco

## Perché
Oscar, 11/12, guardando la pagina di un set su un altro sito: "ha dato un revamp alle pagine dei SET, riusciamo a farlo anche noi?". Oggi la nostra pagina di un set (`#lista-set-…`) è solo il nome, quante carte e il Market Cap, più la griglia delle carte.

## Cosa deve fare
Tutto con i nostri dati e le nostre parole: nessuna fonte nominata (D108), nessun numero copiato da altri.
1. **Intestazione**: nome del set, era (link all'indice d'era), lingua, anno; "N carte che seguiamo" (non diciamo "tutte le carte del set": seguiamo solo quelle del perimetro).
2. **Riquadri del set**: Market Cap PSA 7–10 (come oggi); valore del set in PSA 10 (somma degli Slabprice PSA 10 delle carte che seguiamo); vendite e volume degli ultimi 30 giorni nei nostri dati; quante carte del set hanno venduto almeno una volta in 30 giorni; data dell'ultima vendita.
3. **Tabella delle carte** al posto della sola griglia (con un interruttore tabella/griglia): posizione, carta (immagine, nome, numero, rarità), Slabprice PSA 10, variazione a 30 giorni, Market Cap, vendite a 30 giorni, Gem Rate e gradazioni PSA quando le abbiamo, simbolo dell'allerta prezzo. Ordinabile per colonna; prime 30 e "mostra tutte".
4. **In evidenza**: la carta più cara, la più scambiata, la salita e la discesa più forti a 30 giorni (solo voti con almeno 3 vendite in 90 giorni e non "in dubbio", come per le storie).
5. **Indice del set**: se il set ha un indice (D-indici di set), il grafico e il link; se no, la linea del valore medio delle sue carte.
6. **Per rarità**: carte, valore PSA 10, gradazioni e quota del Market Cap per ogni rarità.
7. **Le più gradate**: le cinque carte con più gradazioni PSA, con link alla popolazione.
8. **Ultime vendite del set**: le 10 più recenti dei nostri dati, con carta, voto, prezzo e data.
9. **Domande**: tre risposte brevi generate dai dati (la carta più cara, quanto vale il set in PSA 10, quale carta si vende di più).

## Cosa non fa
- Niente prezzi raw né prodotti sigillati: non li seguiamo (perimetro).
- Niente popolazioni di altri enti oltre a PSA.
- Non cambia nessun valore: è solo presentazione.

## Finito quando
- [x] Le pagine di tutti i 434 set del catalogo si aprono con la tabella delle carte e senza errori, a 1280 e a 390 px (controllo con Playwright sul sito, 15/12).
- [x] I totali dei riquadri si calcolano dalla stessa lista di carte della tabella (`viewSet(name, list)`); su ogni set la tabella ha una riga per carta (15/12).
- [x] Nessun nome di fonte nel testo delle 434 pagine (controllo con Playwright, 15/12).
- [x] `python -m pytest -q tests` verde (86); STATUS aggiornato.

## Decisioni da Oscar
1. Prima o dopo la beta? Stima: una giornata di lavoro. Proposta: **dopo la beta**, per non toccare il sito nei giorni delle prove.
2. Tabella come vista principale o griglia come oggi con la tabella a scelta?

## Verifica (a lavoro chiuso)
- 11/12: provata in locale con i dati della ricostruzione del 10/12 (151 e Base Set, computer 1280 px e telefono 390 px): tutte le sezioni compaiono, nessun errore nella console, la tabella scorre di lato sul telefono. Le "ultime vendite del set" non ci sono: la pagina principale non ha le vendite delle singole carte (si leggono carta per carta); al loro posto la data dell'ultima vendita del set. Il grafico dell'indice resta sulla pagina dell'indice (link nell'intestazione).
- 15/12: controllo su tutte le 434 pagine di set del sito pubblicato, a 1280 px e a 390 px (Playwright, `#elenco-set-<nome>`). Ogni pagina mostra il nome e la tabella delle carte, nessun errore nella pagina e nessun nome di fonte nel testo. Nota: l'indirizzo delle pagine è `#elenco-set-…`, non `#lista-set-…` come scritto sopra.
