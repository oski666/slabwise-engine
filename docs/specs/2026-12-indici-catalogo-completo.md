# Giro a catalogo completo: prove sugli indici e partenza dal vivo
Stato: fatta (14 dicembre 2026, D385–D386); resta il punto D (giri ricorrenti)

## Perché
Oscar, 12/12: "finito il sigillo non dovevamo ricalcolare tutti gli indici?". Il D340 e il D341 hanno rimandato tutte le prove sugli indici e i giri ricorrenti al catalogo completo. Il catalogo è completo dal 12/12: perimetro sigillato al 99,34% (D380). Da qui gli indici smettono di essere "ricostruiti con il catalogo del giorno" e partono dal vivo (D262, D311).

## Cosa deve fare
**A · Le due prove già registrate, sulle serie di un solo giro**
1. **§69, SlabDex di tutte le lingue** (D339). Bracci A (solo inglesi), Q (giapponesi e cinesi nei posti della loro era) e M; criteri Q1–Q4 del §69; indice Cina pubblicato solo con almeno 10 cinesi con prezzo.
2. **§78, tolleranza nei panieri** (variante T: una voce resta finché ha 6 vendite credibili ed è entro 1,5 × N). Criteri T1–T4 su tutti gli indici. Il codice è da scrivere, dietro un interruttore.
3. **Come gira:** la ricostruzione completa non sta più in una corsa (D352), quindi le prove non rifanno il motore. Partono dalle stime settimanali già salvate nello stato del Sito (`est`, lo stesso che usa l'aggiunta incrementale del §60) e ricalcolano solo gli indici: A, Q e M per il §69, campione e T per il §78. Se lo stato non basta (per esempio le vendite per settimana del paniere), la ricostruzione si divide in parti parallele come nella prova §73.

**B · Una variante da registrare prima di misurare**
4. **§81, entrata rapida delle uscite nuove** (D265, spunto di Samurai nella scheda dei panieri). Una carta uscita da meno di 90 giorni entra al ribilanciamento con peso pieno, senza aspettare le vendite minime di 13 settimane. Gli stessi criteri di fedeltà e di salti del §78. Gira con A.

**C · Partenza dal vivo**
5. Con gli esiti scritti in BACKTEST_PROTOCOL e in DECISIONS, `prototype/data/index_live.json` riceve la data di partenza: dal Sito di quella settimana ogni indice vale 100, le variazioni settimanali si sigillano (D105, D265) e la linea smette di essere a puntini.
6. Prima della partenza gli indici si ricalcolano tutti, una volta, sul catalogo sigillato, con le regole adottate: ere, Giappone, SlabDex (inglese o di tutte le lingue), set, voto, Pokémon.

**D · Giri ricorrenti** (D341). Il secondo giro dello SlabRange (§61b) e il ricontrollo della corsa di Classica e Di mezzo dopo il §72 hanno bisogno della ricostruzione completa. Seguono la rotazione del D352 (un quarto delle carte a settimana) e non bloccano la partenza.

## Cosa non fa
- Non tocca il motore dei prezzi né i valori delle carte (P12: ogni cambiamento al metodo passa da una prova).
- Non cambia le soglie del §69 e del §78 dopo aver visto i risultati.
- Il §52 e il §55 restano verifiche prospettiche: si giudicano il 1° febbraio 2027 sulle settimane dal 13 novembre.

## Finito quando
- [x] §81: lasciata fuori da questo giro (proposta a Oscar il 13/12).
- [x] §69 e §78 misurati, esiti in BACKTEST_PROTOCOL e DECISIONS (D386), detti a Oscar.
- [x] Indici ricalcolati sul catalogo sigillato: ricostruzione completa a tappe del 13/12 (D385); SlabDex di tutte le lingue e indice Cina (D386); METHOD aggiornato.
- [x] `index_live.json` con partenza 14 dicembre 2026; la linea si sigilla dalla prima istantanea della settimana.
- [x] `python -m pytest -q tests` verde (84); STATUS aggiornato.

## Decisioni da Oscar
1. Partenza dal vivo prima della beta (mercoledì 16, se gli esiti arrivano in tempo) o il lunedì dopo?
2. Va bene registrare l'entrata rapida (§81) come terzo braccio, o la lasciamo fuori da questo giro?

## Verifica (a lavoro chiuso)
- A: §69 e §78 misurati senza rifare il motore a parte: bracci calcolati dopo il ciclo nella ricostruzione del sito con `ix_arms`, sulle stime della ricostruzione completa a tappe. Il punto 3 è stato fatto con la ricostruzione completa invece che dallo stato, perché il Dark Blastoise la chiedeva comunque.
- B: l'entrata rapida non è registrata, fuori da questo giro.
- C: partenza dal vivo il 14/12.
- D: aperto (rotazione del D352).
