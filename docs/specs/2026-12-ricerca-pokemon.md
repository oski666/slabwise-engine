# Ricerca globale e Market Cap dei Pokémon
Stato: in corso: A approvata e in costruzione (Oscar, 4/12: "con A partiamo"); B da ristudiare partendo da quello che abbiamo già (pacchetto creator e RWND), per ottimizzarla per i creator

## Perché
Due lavori di sola presentazione prima del congelamento di venerdì 11 dicembre (piano "Slabwise · Piano di integrazione", 4/12): la ricerca in testata trova anche Pokémon, set e indici (A), e una pagina mette in classifica i Pokémon per Market Cap (B). Nessun dato nuovo nel motore, negli indici, in SlabRange o in Slabvalve.

## Cosa deve fare
**A. Ricerca** (solo `prototype/v7/src/app.html`, blocco IIFE della ricerca in fondo, e le stringhe `search_ph`/`search_aria` di riga 85; al massimo qualche riga in `comic.css`)
- Ctrl+K e ⌘K aprono la ricerca come `/`; non scattano se il fuoco è in un altro campo di testo (form contatti, `#reqq`).
- Segnaposto: "Cerca carta, Pokémon, set o cert ( / )", in inglese "Search card, Pokémon, set or cert ( / )".
- Prima restano cert e carte come oggi (massimo 7, stessa regola, stesso ordine). Poi, con almeno 2 lettere, al massimo 3 risultati per gruppo: **Pokémon** (chiavi di `D.index_pokemon`, link all'indice, sottotitolo con numero di carte e variazione a 30 giorni dell'indice), **Set** (valori di `c.set`, link `listHref("set", …)`, numero di carte), **Indici ed ere** (SlabDex, SlabJap, Cina se c'è, ere di `D.indexes`, set di `D.index_sets`, cercati per `ixName`). Confronto in minuscolo e senza accenti solo per i gruppi nuovi.
- I gruppi nuovi entrano nello stesso `hits` prima del controllo di Slabby: Slabby propone la richiesta solo se non c'è nessun risultato (`!hits.length`, come oggi). L'ultima riga resta il rimando a Richieste.
- Frecce, Invio ed Esc come oggi; un titoletto di gruppo non cliccabile che non entra in `hits`.

**B. Market Cap dei Pokémon**
- `slabwise/pokemon_cap.py`, `pokemon_caps(cards)` → `{nome: {"usd": int, "cards": int}}`, con la regola identica al punto 8 di `slabwise/rwnd.py`: per ogni carta con `pokemon`, per ogni voto con `value` e `pop`, senza `off` e senza `stale`, somma `value * pop`; `cards` = carte con quel `pokemon` (come `pokemon_top.cards`). Arrotondamento solo alla fine.
- `rwnd.py` usa la funzione per `cap`; `cap0` e `capq` restano come sono. Test: `pokemon_top` e `pokemon_rise` identici a prima.
- `build_real_data.py`: dopo il ciclo D324 (righe 885–888) `pokemon_cap = pokemon_caps(out_cards)`, aggiunto a `res` (riga 1140).
- Pagina `#pokemon` (`viewPokemonRank`, ramo in `route()` con `nav = "mercato"`): tabella come `.ixcmp` con posizione, Pokémon, Market Cap (`usdK`), carte, variazione dell'indice in 1 mese (`returns.w4` con `ixShown`); ordinata per Market Cap; il nome apre l'indice, un secondo link l'elenco delle carte.
- `LIST_KIND.pokemon`; in `viewList`, per `k === "pokemon"` la cifra del sottotitolo viene da `D.pokemon_cap[v].usd` e non da `capPSA`.
- Ingressi: chip "Classifica per Market Cap" in `#indici-pokemon` e accanto al chip Pokémon in home (riga 432).
- C12 in `scripts/coherence_check.py`: `pokemon_cap` uguale alla somma ricalcolata da `real.json`.
- Testi: titolo "Market Cap dei Pokémon"; sotto "Quanto valgono in tutto le carte PSA di ogni Pokémon che seguiamo: Slabprice per numero di copie gradate. Ci sono i Pokémon con più di 10 carte nel catalogo, inglesi e giapponesi." (vedi decisione 2). I voti pubblicati sono solo PSA 7–10 (controllato sulla home del 4/12: 7, 8, 9, 10), quindi "PSA" basta e "7–10" si può scrivere.
- Voce in `docs/DECISIONS.md` (D359) e una riga in `docs/METHOD.md`.

## Cosa non fa
- Non tocca motore, `slabwise/model.py`, SlabRange, Slabvalve, Occasioni, Allerta prezzo, indici e la loro costruzione, i workflow, l'istantanea sigillata, le animazioni di Slabby.
- Non cambia risultati e ordine della ricerca su carte e cert, né il rimando a Richieste e a Slabby.
- Non cerca sul nome originale delle carte giapponesi e cinesi; nessuna immagine nuova nei risultati.
- C (Slab-Meter dei set), D (avvisi) ed E (link affiliati) non si fanno.

## Finito quando
- [ ] "char" mostra le carte Charizard come oggi, poi "Charizard" tra i Pokémon con il link al suo indice.
- [ ] Un numero di cert dà lo stesso risultato di oggi.
- [ ] "151" o il nome di un set del catalogo porta all'elenco del set con la capitalizzazione già mostrata oggi.
- [ ] "slabdex" e "slabjap" portano ai loro indici.
- [ ] Ctrl+K e ⌘K aprono la ricerca, ma non mentre si scrive nel form contatti o nella ricerca delle richieste.
- [ ] Con un testo senza risultati Slabby propone ancora la richiesta.
- [ ] Su `real.json` di produzione C12 = 0 e C1–C11 come prima.
- [ ] Il primo Pokémon della classifica e la sua cifra coincidono con `pokemon_top` del RWND.
- [ ] La cifra nell'elenco `#elenco-pokemon-<Nome>` coincide con quella in classifica.
- [ ] `pytest` verde, compresi il test di `pokemon_caps` e quello del RWND invariato.
- [ ] Controllo (telefono e computer) senza errori nuovi in console; la tabella si legge su telefono.

## Decisioni da Oscar
1. Testi: il segnaposto della ricerca e titolo e sottotitolo di `#pokemon` (sopra).
2. **Cinesi.** Il piano dice che il Market Cap conta inglesi, giapponesi e cinesi "come negli indici per Pokémon", ma nel codice gli indici per Pokémon e il campo `c.pokemon` usano solo il catalogo inglese e giapponese (`build_real_data.py` righe 853–858: `catalog` e `catalog_ja`; le 21 carte cinesi non hanno `pokemon`). Proposta: scrivere "inglesi e giapponesi" e lasciare il perimetro com'è (aggiungere le cinesi cambierebbe gli indici per Pokémon, che non si toccano).
3. **Pilastro P16.** P16 chiede che ogni Market Cap mostri la concentrazione (peso delle prime 3 carte), la copertura (quante carte del gruppo seguiamo) e separi la crescita dovuta ai prezzi da quella dovuta ai nuovi slab. La tabella del piano non ha nessuna di queste tre cose. Proposta: aggiungere a `pokemon_caps` il peso delle prime 3 carte (`top3`, una colonna o un sottotitolo) e dire nella riga sotto il titolo che si contano solo le carte del catalogo; la separazione prezzi/nuovi slab non c'è nemmeno nel RWND, quindi o si aggiunge (dati della popolazione di un mese fa) o si registra un'eccezione a P16 con una voce in DECISIONS.
4. Nota: la colonna "Capitalizzazione" dell'elenco carte (`capPSA`) usa una regola un po' diversa (esclude i voti senza vendite proprie, `noOwn`, e non esclude `stale`): la cifra in alto dell'elenco del Pokémon sarà quella della classifica, ma la somma delle righe può differire di poco. Va bene così, o la cifra in alto dell'elenco del Pokémon resta `capPSA` e la classifica spiega la differenza?

## Verifica (a lavoro chiuso)
