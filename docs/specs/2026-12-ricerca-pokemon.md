# Ricerca globale e Market Cap dei Pokémon
Stato: finita (4 dicembre 2026), verificata sul sito; da ricontrollare dopo la prossima pubblicazione due correzioni in avanti ("151" e la pagina degli indici). Approvate da Oscar il 4/12: A "con A partiamo", B "facciamo come dici tu".

## Perché
Due lavori di sola presentazione prima del congelamento di venerdì 11 dicembre (piano "Slabwise · Piano di integrazione", 4/12): la ricerca in testata trova anche Pokémon, set e indici (A), e una pagina mette in classifica i Pokémon per Market Cap (B). Nessun dato nuovo nel motore, negli indici, in SlabRange o in Slabvalve.

## Cosa deve fare
**A. Ricerca** (solo `prototype/v7/src/app.html`, blocco IIFE della ricerca in fondo, e le stringhe `search_ph`/`search_aria` di riga 85; al massimo qualche riga in `comic.css`)
- Ctrl+K e ⌘K aprono la ricerca come `/`; non scattano se il fuoco è in un altro campo di testo (form contatti, `#reqq`).
- Segnaposto: "Cerca carta, Pokémon, set o cert ( / )", in inglese "Search card, Pokémon, set or cert ( / )".
- Prima restano cert e carte come oggi (massimo 7, stessa regola, stesso ordine). Poi, con almeno 2 lettere o con un numero di 2–4 cifre (un set come 151; dal 5 cifre in su è un cert), al massimo 3 risultati per gruppo: **Pokémon** (chiavi di `D.index_pokemon`, link all'indice, sottotitolo con numero di carte e variazione a 30 giorni dell'indice), **Set** (valori di `c.set`, link `listHref("set", …)`, numero di carte), **Indici ed ere** (SlabDex, SlabJap, Cina se c'è, ere di `D.indexes`, set di `D.index_sets`, cercati per `ixName`). Confronto in minuscolo e senza accenti solo per i gruppi nuovi.
- I gruppi nuovi entrano nello stesso `hits` prima del controllo di Slabby: Slabby propone la richiesta solo se non c'è nessun risultato (`!hits.length`, come oggi). L'ultima riga resta il rimando a Richieste.
- Frecce, Invio ed Esc come oggi; un titoletto di gruppo non cliccabile che non entra in `hits`.

**B. Market Cap dei Pokémon**
- `slabwise/pokemon_cap.py`, `pokemon_caps(cards, …)` → `{nome: {"usd", "cards", "rank", "top3", "top3_share", e quando le popolazioni sono rilette "ch", "ch_price", "ch_slabs"}}` (D359), con la regola identica al punto 8 di `slabwise/rwnd.py`: per ogni carta con `pokemon`, per ogni voto con `value` e `pop`, senza `off` e senza `stale`, somma `value * pop`; `cards` = carte con quel `pokemon` (come `pokemon_top.cards`). Arrotondamento solo alla fine.
- `rwnd.py` usa la funzione per `cap`; `cap0` e `capq` restano come sono. Test: `pokemon_top` e `pokemon_rise` identici a prima.
- `build_real_data.py`: dopo il ciclo D324 (righe 885–888) `pokemon_cap = pokemon_caps(out_cards)`, aggiunto a `res` (riga 1140).
- Pagina `#pokemon` (`viewPokemonRank`, ramo in `route()` con `nav = "mercato"`): tabella come `.ixcmp` con posizione, Pokémon, Market Cap (`usdK`), carte, variazione dell'indice in 1 mese (`returns.w4` con `ixShown`); ordinata per Market Cap; il nome apre l'indice, un secondo link l'elenco delle carte.
- `LIST_KIND.pokemon`; in `viewList`, per `k === "pokemon"` la cifra del sottotitolo viene da `D.pokemon_cap[v].usd` e non da `capPSA`.
- Ingressi: chip "Classifica per Market Cap" in `#indici-pokemon` e accanto al chip Pokémon in home (riga 432).
- C12 in `scripts/coherence_check.py`: `pokemon_cap` uguale alla somma ricalcolata da `real.json`.
- Testi: titolo "Market Cap dei Pokémon"; sotto "Quanto valgono in tutto le carte PSA di ogni Pokémon che seguiamo: Slabprice per numero di copie gradate. Ci sono i Pokémon con più di 10 carte nel catalogo, inglesi, giapponesi e cinesi.". I voti pubblicati sono solo PSA 7–10 (controllato sulla home del 4/12: 7, 8, 9, 10), quindi "PSA" basta e "7–10" si può scrivere.
- Voce in `docs/DECISIONS.md` (D359) e una riga in `docs/METHOD.md`.

## Cosa non fa
- Non tocca motore, `slabwise/model.py`, SlabRange, Slabvalve, Occasioni, Allerta prezzo, indici e la loro costruzione, i workflow, l'istantanea sigillata, le animazioni di Slabby.
- Non cambia risultati e ordine della ricerca su carte e cert, né il rimando a Richieste e a Slabby.
- Non cerca sul nome originale delle carte giapponesi e cinesi; nessuna immagine nuova nei risultati.
- C (Slab-Meter dei set), D (avvisi) ed E (link affiliati) non si fanno.

## Finito quando
- [x] "char" mostra le carte Charizard come oggi, poi "Charizard" tra i Pokémon con il link al suo indice.
- [x] Un numero di cert dà lo stesso risultato di oggi.
- [ ] "151" o il nome di un set del catalogo porta all'elenco del set con la capitalizzazione già mostrata oggi.
- [x] "slabdex" e "slabjap" portano ai loro indici.
- [x] Ctrl+K e ⌘K aprono la ricerca, ma non mentre si scrive nel form contatti o nella ricerca delle richieste.
- [x] Con un testo senza risultati Slabby propone ancora la richiesta.
- [x] Su `real.json` di produzione C12 = 0 e C1–C11 come prima.
- [x] Il primo Pokémon della classifica e la sua cifra coincidono con `pokemon_top` del RWND.
- [x] La cifra nell'elenco `#elenco-pokemon-<Nome>` coincide con quella in classifica.
- [x] `pytest` verde, compresi il test di `pokemon_caps` e quello del RWND invariato.
- [x] Controllo (telefono e computer) senza errori nuovi in console; la tabella si legge su telefono.

## Decisioni da Oscar
1. Testi: approvati il 4/12 ("con A partiamo"; per B "facciamo come dici tu").
2. Cinesi: **correzione mia del 4/12**. Avevo scritto che le carte cinesi non hanno `pokemon`: è sbagliato. Il catalogo principale contiene anche le cinesi, e sul `real.json` del 4/12 hanno il Pokémon 983 giapponesi, 790 inglesi e 12 cinesi. Il piano aveva ragione: il perimetro è inglesi, giapponesi e cinesi.
3. P16 e creator (Oscar, 4/12: "facciamo come dici tu"), D359: una funzione sola in Python letta da RWND, pacchetto creator e pagina; con il Market Cap la posizione, il numero di carte, le 3 voci che pesano di più e la loro quota; la scomposizione prezzi/nuovi slab solo quando le popolazioni sono state rilette (oggi no). Il pacchetto creator legge `D.pokemon_cap` invece di calcolare nel browser; il riquadro "Quanto vale…?" aggiunge la posizione e la quota delle prime 3.
4. La colonna "Capitalizzazione" delle righe dell'elenco resta `capPSA` (regola leggermente diversa); la cifra in alto dell'elenco del Pokémon è quella della classifica.

## Verifica (a lavoro chiuso)

### Lavoro A, sul sito pubblicato (4 dicembre 2026, 17:35–17:55 UTC; Sito del push delle 14:10 UTC finito con successo, home con "Cerca carta, Pokémon, set o cert ( / )"; browser di Claude, computer)
1. "char": le 7 carte di prima (Charizard Base Set in testa), poi gruppo Pokémon con Charizard (137 carte, link `#indice-pk%3ACharizard`) e Charmander, poi gruppo Set con i tre mazzi Charizard. ✔
2. Cert 10043512 (una copia di Charizard Base Set): una riga "Cert 10043512 · cerca la storia di questa copia", link `#cert-10043512`, come prima. ✔
3. "Neo Genesis": carte del set, poi gruppo Set con "Neo Genesis · 32 carte nel catalogo" (`#elenco-set-Neo%20Genesis`). ✔ **"151": solo le carte, nessun gruppo Set** ✘: la regola "almeno 2 lettere" escludeva un nome di set fatto di cifre. Correzione in avanti: i gruppi compaiono anche con un numero di 2–4 cifre (da 5 cifre in su resta un cert); regola aggiornata sopra. Ricontrollato sul sito alle 20:25 UTC: "151" mostra il gruppo Set con 151 (17 carte, `#elenco-set-151`), Pokémon Card 151 e Collection 151. ✔
4. "slabdex" → SlabDex (`#indice-tutto`); "slabjap" → SlabJap (`#indice-Giappone`). ✔ Anche "pokemon" senza accento trova le carte.
5. Ctrl+K con il fuoco sulla pagina porta il fuoco nella ricerca (`#q`); dentro `#reqq` nella pagina `#richieste` il fuoco resta in `#reqq`. ✔ (⌘K non provato: il browser di prova non è un Mac.)
6. "zzqx" e "zzqy": nessun risultato, dopo 1,2 s Slabby propone "non ce l'ho ancora. Vuoi che la chieda io?" con il pulsante visibile. ✔
7. Console: nessun errore. ✔

### Lavoro B, sul sito pubblicato (4 dicembre 2026, 19:15–19:35 UTC; Sito del dispatch delle 14:57 UTC, finito alle 18:00 con successo, real.json dell'artefatto)
1. `pokemon_cap` con 64 Pokémon, `pokemon_cap_since` 2026-11-16; Charizard primo con 1.086.732.940 $. ✔
2. Controlli di coerenza: C1–C6 = 0, C7 = 49 (come prima), C8–C11 = 0, **C12 = 0**, C13 = 0. ✔
3. RWND (`slabwise.rwnd.compute`): `pokemon_top` = Charizard, 1.086.732.940 $, 137 carte, uguale al primo di `pokemon_cap`. ✔
4. Istantanea delle popolazioni `data/raw/tcgcharts/pop_snapshots/2026-12-04.json` nei dati privati. ✔
5. `#pokemon`: titolo "Market Cap dei Pokémon", 64 righe, Charizard primo ($1,1 mld, 137 carte, prime 3 al 13,7%, indice −9,9% in un mese); `#elenco-pokemon-Charizard` dice "137 carte · capitalizzazione PSA 7–10 $1,1 mld", stessa cifra. ✔ Chip "Classifica per Market Cap" in home e in `#indici-pokemon`. ✔
6. Telefono (390×844): la tabella si legge, colonne ridotte a posizione, Pokémon, Market Cap e indice, niente sovrapposizioni. ✔
7. Console: **un errore** aprendo direttamente una pagina degli indici: "Cannot access 'pct' before initialization" in `viewIndices`. Non viene da B: dal 22 novembre (D334) la funzione dichiarava un suo `pct` per la quota di PSA 10, che oscurava quello generale usato prima nella stessa funzione. Correzione in avanti: il nome locale è ora `pctS`. Ricontrollato il 5/12 alle 06:07 UTC: `#indici-pokemon` aperto direttamente e poi `#indici` si caricano, console senza errori. ✔

