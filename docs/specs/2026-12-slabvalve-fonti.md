# Slabvalve con tutte le fonti
Stato: proposta (9 dicembre 2026). Oscar, 9/12: "tutte le fonti per la Slabvalve!", poi "facciamo A e intanto testiamo B": per la beta la Slabvalve resta sugli annunci eBay, detto chiaro sulla pagina; intanto si prova a raccogliere gli annunci degli altri mercati.

## Perché
La Slabvalve confronta le copie in vendita adesso con quelle vendute in 30 giorni (D225, D303). Le vendite le abbiamo da tutte le fonti, gli annunci attivi solo da eBay (USA, Italia, Germania, Spagna). Per questo dal 1/12 il confronto usa solo le vendite eBay (D303): con tutte le vendite ma solo gli annunci eBay ogni carta sembrerebbe più scarsa di quanto è. Le carte giapponesi si vendono soprattutto in Giappone, dove eBay pesa poco.

## Cosa deve fare
- Contare gli annunci attivi (copie in vendita adesso, per carta e voto PSA) anche fuori da eBay, con lo stesso lettore dei titoli delle vendite (P4), solo numeri (nessun annuncio salvato, come per eBay).
- Per ogni mercato contato, usare nel confronto le vendite dello stesso mercato: annunci e vendite restano sempre dagli stessi posti (la regola di D303, allargata).
- Mostrare sulla pagina da quali mercati viene il conteggio.

## Fonti, dalla prova del 9/12
- **Yahoo! Auctions (Giappone)**: la pagina di ricerca degli annunci attivi è permessa dal robots.txt (vietata solo quella delle aste chiuse) e contiene i titoli degli annunci nei dati della pagina. Prova: «PSA10 リザードンex 201/165» → circa 31 annunci, i titoli letti sono proprio quella carta. Da misurare la precisione su 30 carte. Prima candidata.
- **Mercari (Giappone)**: la pagina di ricerca arriva vuota dal server (si riempie nel browser) e le sue API sono vietate dal robots.txt. Esclusa, salvo un accesso ufficiale.
- **SNKRDUNK**: oggi abbiamo solo la raccolta fatta dal browser di Oscar (scambi, ferma al 13/11). Le copie in vendita sono sulla pagina della carta, dietro una protezione che dal server non si passa (non la aggiriamo). Da valutare: raccolta dal browser come per gli scambi.
- **Cardova**: abbiamo solo le aste chiuse. Le aste aperte sono da verificare (pagina, permessi).

## Cosa non fa
- Nessuna protezione aggirata, nessun annuncio salvato (solo conteggi con la data), nessuna spesa (P19).
- Non tocca il motore, i valori, SlabRange.

## Finito quando
- [x] Yahoo! Auctions registrata in DATA_SOURCES, D388 prima del codice (15/12).
- [x] Precisione misurata su 30 carte giapponesi (§83, 15/12): 95,0%, passa al limite (D389).
- [ ] Sulla scheda di una carta giapponese la Slabvalve conta gli annunci e le vendite di eBay e di Yahoo! Auctions, e dice da quali mercati (codice fatto il 15/12, D389: `on_sale_ja`, workflow «Annunci giapponesi»; per ora solo le 218 carte con nome giapponese nel catalogo).
- [ ] pytest verde, Controllo senza errori nuovi.

## Decisioni da Oscar
- Ordine delle fonti: Yahoo! Auctions prima (si può fare dal server), poi SNKRDUNK dal browser, Cardova da verificare.
- Quando: dopo la beta (prima settimana), come da strada A.

## Verifica (a lavoro chiuso)
Da scrivere a lavoro chiuso, riga per riga.
