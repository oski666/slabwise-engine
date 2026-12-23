# SlabRange · lettura del backtest §90 del 21 dicembre 2026

Il 76,01% misura la quota di vendite nella fascia P sulle 658.223 osservazioni di giudizio dalla settimana del 1° giugno. Non è la probabilità individuale di una stima corretta. Il codice pesa ogni vendita allo stesso modo. La liquidità conta le vendite pulite della carta nelle 52 settimane precedenti, sommando i voti.

| Vendite precedenti | Quota stimata del campione¹ | P | E3 | Differenza in punti |
|---|---:|---:|---:|---:|
| 0–5 | 0,22–0,57% | 57,29% | 58,33% | +1,04 |
| 6–25 | 1,80–2,21% | 62,72% | 66,10% | +3,38 |
| 26 o più | 97,53–97,67% | 76,36% | 76,08% | −0,28 |

¹ Limiti esterni arrotondati per eccesso di ampiezza. Per ciascuno dei tre metodi A, P, E3 sul medesimo campione la media ponderata delle coperture per gruppo deve coincidere con il totale entro 0,0001 (due arrotondamenti a quattro decimali). Intersezione dei vincoli con quote non negative e somma uno. Sono quote di vendite, non quote del catalogo né intervalli statistici. Riproduzione con `python scripts/coverage_mix.py` sul [riepilogo del test](../results/slabrange/summary_E3.json) alla revisione 4567bd0.

## Conseguenze

E3 migliora Classica di 6,92 punti e Di mezzo di 4,39, ma perde 3,39 punti su Spada e Scudo. Mancano S1, S8 e S9. Resta P. Le tabelle marginali non dicono quanto del problema delle ere dipenda dalla liquidità.

Il [test](../scripts/slabrange_e_test.py) misura P prima della sostituzione prevista da D304. Il [sito](../prototype/build_real_data.py) usa una fascia alternativa quando manca il gruppo o il valore resta fuori. Perciò il 76,01% non certifica la copertura della pagina online. Nel campione P il valore resta fuori nel 0,34% dei casi. I gruppi assenti non sono misurati da questa percentuale.

Per il prossimo confronto conservare per era × liquidità × voto i conteggi esatti, gli sforamenti sopra e sotto e l'origine della fascia. Separare le vendite dalla media per carta e confrontare solo versioni pubblicate prima dello scambio, come previsto in D406. Nessuna modifica alle soglie o ai prezzi.
