# Prezzo per mercato e prezzo "arrivato a casa"
Stato: fatta (16 dicembre 2026, D394); approvata come idea da Oscar il 5/12 ("scheda dopo la beta")

## Perché
Lo Slabprice è un valore solo per carta e voto. Chi compra però sceglie dove comprare: in Giappone, alle aste americane o sui marketplace. A parità di carta i prezzi cambiano, e il costo vero per chi vive in Italia include spedizione, dogana e commissioni. La misura dell'11/12 (scheda dell'arbitraggio) dice che fra Giappone ed eBay il rapporto mediano è 1,00, ma per una carta su quattro lo scarto supera il 20%. Quindi non correggiamo il valore: mostriamo lo scarto per singola carta.

## Cosa deve fare
1. **Mercati.** Raggruppiamo le vendite per dove sono avvenute, con nomi generici sul sito (D108, niente nomi di fonti):
   - "Giappone": mercati giapponesi e aste giapponesi;
   - "Aste": case d'asta americane;
   - "Marketplace": le altre vendite online.
2. **Scarto dallo Slabprice.** Per ogni carta e voto, e per ogni mercato con almeno 5 vendite negli ultimi 90 giorni, calcoliamo:
   - la mediana del mercato e il suo rapporto con lo Slabprice;
   - un intervallo, così che un campione piccolo non sembri uno scarto vero.

   Sulla scheda della carta compare una riga per mercato, per esempio: "Giappone: −12% (da −20% a −3%), 14 vendite".
3. **Arrivato a casa (stima).** Per chi compra dall'Italia, per ogni mercato sommiamo:
   - prezzo mediano;
   - commissione del compratore (aste);
   - spedizione assicurata stimata;
   - dazio (0% per le carte da collezione);
   - IVA d'importazione al 22% sul totale fuori dall'UE.

   Le tabelle dei costi sono nostre stime, scritte in `data/costi_mercato.json` con la data. La pagina dice chiaramente che sono stime.
4. **Il mercato più conveniente.** Sulla scheda una frase sola, solo se l'intervallo non comprende lo zero, per esempio: "Arrivata a casa, oggi questa carta costa meno comprata in Giappone (circa −15%)".
5. **Controllo.** Prima di mostrarlo, sui dati di oggi contiamo:
   - quante carte e voti hanno almeno 2 mercati con 5 vendite;
   - quanti scarti hanno un intervallo che esclude lo zero.

   Se sono pochi, la sezione si mostra solo dove serve.

## Cosa non fa
- Non cambia lo Slabprice né nessun valore (P12: nessuna prova sul metodo, è solo presentazione).
- Niente mercati europei separati: oggi non li distinguiamo (eBay non dice il paese).
- Niente nomi di piattaforme sul sito (D108).
- Non è un consiglio d'acquisto: sono stime. Chiamarlo "Occasioni" resta un'altra cosa (D313).

## Finito quando
- [ ] Le righe per mercato si calcolano nel costruttore del sito, con test (intervallo, soglia di 5 vendite).
- [ ] `data/costi_mercato.json` con le stime dei costi, la data e le fonti in DATA_SOURCES.
- [ ] Sezione sulla scheda della carta, su telefono e computer, in italiano e inglese.
- [ ] Il conteggio del punto 5 è scritto qui.
- [ ] METHOD e STATUS aggiornati; `python -m pytest -q tests` verde.

## Decisioni di Oscar (16/12, D394)
- Mercati: i tre gruppi vanno bene.
- Arrivato a casa: con la scelta del paese.
- Dove: sulla scheda della carta e anche con la colonna nelle liste.

## Domande della proposta
1. **Mercati.** Vanno bene i tre gruppi (Giappone, Aste, Marketplace) o li vuoi diversi?
2. **Arrivato a casa.** Solo per l'Italia, o anche con la scelta del paese, per esempio Svizzera o Stati Uniti?
3. **Dove.** Solo sulla scheda della carta, o anche una colonna "meno cara in…" nelle liste?

## Verifica (a lavoro chiuso, 16/12)
1. Righe per mercato calcolate dopo il costruttore (`scripts/mercati.py`), con test sui gruppi, sulla soglia di 5 vendite, sull'intervallo, sul fattore 4 e sulla regola D302 (`tests/test_mercati.py`): ✓. Si calcolano nello script e non nel costruttore, così la calibrazione e la catena non cambiano.
2. `data/costi_mercato.json` con le stime, la data e le fonti in DATA_SOURCES: ✓. I paesi sono 10: Italia, Germania, Francia, Spagna, Paesi Bassi, Belgio, Austria, Svizzera, Regno Unito, Stati Uniti.
3. Sezione sulla scheda della carta, provata a 1280 e 390 px, in italiano e in inglese, con il cambio di paese (Italia → Stati Uniti cambia i totali): ✓. Su telefono la tabella scorre di lato: le colonne «arrivata a casa» e «sullo Slabprice» vengono per prime.
4. Conteggio del punto 5, sulle vendite fino al 6/12 (dal 16/9): 7.989 voti con almeno un mercato da 5 vendite (Marketplace 7.815, Aste 1.710, Giappone 865) e 2.092 con due o più. Il mercato più conveniente è certo in 832 voti per chi compra dall'Italia (Giappone 510, Aste 224, Marketplace 98) e in 715 per chi compra dagli Stati Uniti (Marketplace 453, Aste 258, Giappone 4). La sezione compare solo dove c'è almeno un mercato.
5. METHOD (§8e) e STATUS aggiornati; `python -m pytest -q tests` verde: ✓.
- Anche negli elenchi: «Meno cara: …» nei riquadri e una colonna nella tabella del set, solo dove lo scarto è certo.
- Da sapere: la mediana del Marketplace sta spesso sopra lo Slabprice (per esempio +14,7% in sv03.5-199 PSA 10). È lo stesso ritardo del modello che stiamo provando a correggere con il §85.
