# Verifica delle stampe · D407
Scopo: ridurre la revisione manuale separando conflitti di identità e prezzi insoliti.
Prima prova isolata, senza scritture sulle vendite. Verificare che due promo corrette
restino distinte da tre carte con numeratore uguale, controllare gli allarmi sui campioni
storici e produrre scenari singoli separati dalle stime pubbliche.

## Esito
- Due titoli 014/P conservati, tre 014/172 in verifica.
- Campioni e limiti registrati in §91b. Non trasferire dati privati nei test.
- Scenari singoli ricavati da D275. Prova congiunta separata descritta sotto.
- Avvio locale provato con repository temporaneo e quattro archivi sintetici, senza modifiche.
- Nessun collegamento ai workflow. Nessuna decisione automatica su vendite o prezzi.

## Verifica del 23 dicembre 2026

Il CSV locale di lavoro contiene 3.247.206 righe. Con il catalogo locale corretto per
Charizard, il controllo lascia da parte 176 decisioni manuali e segnala 4.947 righe.
Altre 1.210.886 hanno informazioni insufficienti. Il controllo separato dei quattro
archivi Git locali (7050abf) verifica 4.000.807 righe e ne esamina 3.999.840 dopo i
filtri di pagamento ed esclusione. Segnala 6.574 righe prima delle decisioni manuali.
Le due popolazioni si sovrappongono e i conteggi non sono sommabili.

Nel precedente scenario locale joint-charizard-v2, a fattori fissi, si simulano
356 rimozioni su 174 stampe. Su 696 combinazioni stampa/voto, 62 si spostano di oltre
il 5% e 4 perdono la stima. Lo scenario ha un perimetro distinto dalla scansione.
Controllare prima ja:s12-033 (numeratore 033, denominatori 088 e 098, nome e set
incoerenti), ja:pcg-promos-80 e pl3-20. Verificare foto, identificativi e catalogo
prima di decidere. Nessuna correzione automatica. Restano le prove indipendenti di §91.
