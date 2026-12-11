# Arbitraggio: la stessa slab venduta più volte e il divario fra mercati
Stato: in corso (approvata da Oscar l'11 dicembre 2026, punti 1 e 2; priorità assoluta, congelamento della beta annullato). Decisione D378, prova §79.

## Perché
Si compra dove costa meno (SNKRDUNK, Cardova, aste) e si rivende dove costa di più (eBay). Il rischio è contare la stessa copia più volte (liquidità, Slabvalve, conteggi) e prendere per un trend il ricarico di chi rivende. Oscar, 11/12: "questa roba con assoluta urgenza deve prendere priorità nella sistemazione del progetto".

## Misura (11 dicembre 2026, dati privati)
- SNKRDUNK / eBay, stessa stampa × voto × settimana: rapporto mediano **1,00** (50.841 settimane, 1.514 carte; p10–p90 0,69–1,51). Per carta (1.223 con almeno 8 settimane): 301 oltre ±20%, 116 oltre ±30%; il divario di una carta si ripete poco (correlazione 0,42 fra le due metà del periodo). **Nessuna correzione generale fra mercati.**
- Copie rivendute dove c'è il cert: Cardova 5,3% delle 223.899 slab (28% delle rivendite entro 60 giorni, prezzo +19% mediano); Fanatics 9,9% delle 6.507 (53%, +25%).
- Le vendite eBay e SNKRDUNK lette da tcgcharts (l'85% dell'archivio) non hanno il cert; circa lo 0,9% dei titoli eBay ne scrive uno.

## Cosa deve fare
1. Conteggi per **copie diverse**: `sales90`, `n30`, `n30e` contano una volta le vendite con lo stesso cert (`slabwise/chains.py`). Il valore non cambia: lo stesso cert ha già il suo termine di copia `q_k` nel modello (P9).
2. **Cert dal titolo** delle vendite tcgcharts, dietro `SLABWISE_TITLE_CERT`; entra nel Sito solo se passa la prova §79.
3. Più avanti (scheda a parte quando serve): divario per carta come controllo e come funzione per Occasioni e creator; Allerta prezzo e storie che distinguono una copia rivenduta da cert diversi.

## Cosa non fa
- Non salva item e cert degli annunci eBay dopo la chiusura: la licenza eBay §8.1 lo vieta (D378).
- Non scarta vendite vere: una copia rivenduta resta con tutti i suoi prezzi (P8).
- Nessuna correzione generale fra mercati (la misura dice 1,00).

## Finito quando
- [x] Misura dei cert ripetuti e del divario, esito scritto (11/12)
- [x] Conteggi per copie diverse nel costruttore del sito, con test
- [x] Cert dal titolo dietro la variabile, con test; prova §79 registrata prima della misura
- [x] Prova §79 misurata ("Prova catene"), esito scritto nel protocollo; se passa, variabile accesa nel Sito
- [ ] Prima costruzione del sito con i conteggi nuovi: controllo di coerenza C2 (`sales90` ≤ `sales_all`) senza errori

## Decisioni da Oscar
- Nome della funzione sul divario per carta (punto 3), quando arriva.

## Verifica (a lavoro chiuso)
- Prova §79 (11/12, corsa 48819552048): K1 e K2 passano (errore 0,13335 contro 0,13337; copertura 84,3% contro 77,5%), 714 carte, 18.335 vendite con il cert dal titolo, 90 doppioni in più. `SLABWISE_TITLE_CERT=1` acceso nel Sito e nella Diagnosi.
