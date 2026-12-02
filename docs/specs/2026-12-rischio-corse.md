# Rischio di corsa: prevedere le carte che rischiano un prezzo anomalo

Stato: proposta (2 dicembre 2026). Decisione D355, prova nel protocollo §76.

## Perché
Oscar, 2/12: "dobbiamo creare un modello di analisi interno in grado di prevedere queste situazioni anomale e non condurci sempre fuori strada". Oggi ce ne accorgiamo dopo: il Kyogre e il Groudon di Double Crisis, il Charizard G, Lugia e Mewtwo promo sono stati trovati dopo che il valore si era già mosso, o era già stato difeso a torto.

## Cosa sappiamo già (dati del sito del 30/11, 12.352 voti con almeno 30 settimane di storia)
Le 139 corse d'asta del 2026 (vendita d'asta oltre 5 volte il valore di 8 settimane prima, su 127 carte):
- **PSA 10**: il 78% delle corse, contro il 24% dei voti.
- **Poche vendite e prezzo alto**: fra i voti con meno di 5 vendite nel 2025, corrono il 18,4% di quelli sopra 10.000 $ e il 6,3% di quelli fra 1.000 e 10.000 $, contro lo 0,5% di quelli sotto 1.000 $; i voti con oltre 20 vendite all'anno quasi mai (0 su 18 sopra 1.000 $).
- **Il set si contagia**: in un set dove una carta ha già corso, corre il 12,8% delle altre carte, contro il 4,1% del catalogo (Call of Legends 11 carte, Gold Silver to a New World 6, Expedition 5, promo Nintendo e BW 5 e 4).
- **Più inglesi che giapponesi**: le stampe giapponesi sono il 68% dei voti ma il 32% delle corse.

## Cosa costruiamo
1. `slabwise/risk.py`: per ogni carta × voto, ogni settimana, un punteggio da 0 a 100 con un modello semplice e leggibile (regressione logistica, una decina di variabili): vendite dell'ultimo anno, valore, quota d'asta, voto, popolazione PSA, era e lingua, corse già viste nel set e nella carta nelle 26 settimane prima, distanza fra l'ultima vendita e il valore, settimane dall'ultima vendita.
2. Prova §76: stima fino al 30 giugno, giudizio sulle corse da luglio a novembre.
3. Se passa: controllo **H10** nel bollettino ("carte ad alto rischio con una vendita nuova questa settimana") e una riga nella issue settimanale delle vendite da controllare, così Oscar guarda prima quelle.
4. Le vendite che Oscar conferma entrano nel registro come "confermata" (D355) e contano per intero.

## Cosa non fa
Non cambia nessun valore e non scarta nessuna vendita: dice dove guardare prima.

## Verifica (D346)
- [ ] D355 e §75, §76 registrati prima delle misure
- [ ] §75 misurato, esito scritto
- [ ] §76 misurato, esito scritto
- [ ] H10 nel bollettino (solo se §76 passa)
- [ ] METHOD aggiornato
