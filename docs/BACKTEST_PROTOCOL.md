# Protocollo di backtest

**Versione 1.0 · 23 ottobre 2026 · registrato prima di qualsiasi risultato**

Questo protocollo fissa in anticipo come confrontiamo i metodi e quando dichiariamo che un metodo è migliore (pilastro P12). Le soglie qui sotto non si cambiano dopo aver visto i risultati; se servisse, si apre una voce in `DECISIONS.md` e si rifà tutto il confronto.

## 1. Dati

**Fase S (simulata).** Un mercato simulato (`slabwise/sim.py`) di cui conosciamo il valore vero di ogni atomo in ogni settimana. Deve riprodurre i fenomeni reali che conosciamo:

- liquidità a coda lunga (poche carte vendono ogni settimana, la maggior parte poche volte l'anno);
- fattori di mercato per era, con una fase di crescita, un crollo rapido e fasi piatte;
- picchi da evento su singole carte, che poi rientrano;
- scala dei voti diversa da carta a carta;
- qualità della singola copia (centratura, estetica) e rivendite dello stesso slab;
- case d'asta con premio sistematico rispetto a eBay;
- contaminazione: voto sbagliato nel titolo, raw venduta come graded, falsi e ristampe, variante sbagliata, lotti, Best Offer con il prezzo chiesto, aste non pagate o gonfiate, duplicati tra fonti, "inondazione" di annunci falsi su una carta.

Si usano 5 semi casuali diversi; i risultati si riportano come mediana tra i semi.

**Fase R (reale).** Quando avremo vendite reali con singole transazioni, stesso confronto con la metrica 2.2. Nessuna conclusione della fase S si presenta come reale.

## 2. Metriche

Si valuta ogni settimana, dopo 26 settimane di riscaldamento. I parametri del nostro modello si stimano solo sulle prime 52 settimane e poi restano fermi.

1. **Errore sul valore vero (EV).** Mediana di |log(stima / valore vero)|, sugli atomi che hanno almeno una vendita genuina nel passato. Riportata in totale e per fascia di liquidità: alta (≥ 1 vendita a settimana), media (≥ 1 al mese), bassa (≥ 1 a trimestre), rarissima (meno).
2. **Errore sulla vendita successiva (ES).** Mediana di |log(stima del giorno prima / prezzo della vendita genuina successiva)|. È l'unica metrica calcolabile anche sui dati reali; serve a verificare che si muova insieme a EV.
3. **Rumore (RU).** Mediana di |variazione settimanale della stima − variazione vera|: quanto la stima si muove senza motivo.
4. **Ritardo nel crollo (RC).** Nelle settimane dopo il crollo simulato, errore mediano EV dell'era colpita: quanto ci mette la stima a raggiungere il mercato.
5. **Calibrazione (CA).** Quota di casi in cui la forchetta all'80% contiene il valore vero (solo per i metodi che producono una forchetta).
6. **Robustezza (RB).** EV al variare della contaminazione: 0%, 10%, 20%, 35%, 50% delle vendite.
7. **Deal (DP / DR).** Su annunci simulati (genuini e contaminati): precisione = quota dei deal segnalati che sono genuini e valgono davvero almeno il 10% più del prezzo; richiamo = quota dei veri deal trovati.
8. **Copertura (CO).** Quota degli atomi per cui il metodo produce una stima.

## 3. Confronto

Ogni metodo riceve lo stesso flusso di vendite.

- **Modalità A (stimatore puro).** Tutti i metodi ricevono le vendite già passate dal livello di identità (duplicati, cert, lotti, Best Offer). Misura la qualità della formula.
- **Modalità B (filiera completa).** Ogni concorrente riceve il flusso con i soli filtri che dichiara pubblicamente; noi con il nostro livello di identità. Misura il prodotto finito.

Metodi in gara: ultima vendita; mediana a fasce con guardia sui bassi (tcgcharts); media pesata per età (PriceCharting); ultima vendita spostata dall'indice (Card Ladder); prototipo Slabwise v0 (recinto asimmetrico + mediana pesata + riferimento con k=3, simile alla pila di regole TCGBerg); Modello a Valore Latente (LVM).

## 4. Criteri di successo (pre-registrati)

Il Modello a Valore Latente diventa il metodo ufficiale solo se, in modalità A, con contaminazione base:

| # | Criterio | Soglia |
|---|---|---|
| S1 | EV totale | almeno 20% più basso del miglior concorrente |
| S2 | EV per fascia | mai peggiore del miglior concorrente in nessuna fascia |
| S3 | Rumore RU | il più basso tra tutti i metodi |
| S4 | Calibrazione CA | tra 75% e 85% |
| S5 | Robustezza | EV al 35% di contaminazione non più del 50% sopra EV a contaminazione base |
| S6 | Deal | precisione ≥ 80% |
| S7 | Ritardo nel crollo | EV dell'era colpita, nelle 8 settimane dopo il crollo, più basso di tutti i concorrenti |

Se un criterio non è soddisfatto si dice quale, nel report, senza aggiustare le soglie.

## 5. Non regressione della v1.2 (registrato il 23 ottobre 2026, prima del codice)

La v1.2 sostituisce la v1.1 solo se, rifacendo l'intero protocollo con gli stessi semi e gli stessi scenari (risultati v1.1 in `results/v1.1/summary.json`), tutte queste condizioni sono vere:

| # | Condizione |
|---|---|
| N1 | EV totale, ES e RC dell'LVM non più del 2% (relativo) sopra la v1.1 |
| N2 | EV dell'LVM in ogni fascia di liquidità non più del 5% (relativo) sopra la v1.1 |
| N3 | Calibrazione CA tra 75% e 85%, oppure più vicina all'80% della v1.1 (78,6%) |
| N4 | Precisione dei deal ≥ 80% |
| N5 | Scenario sfavorevole: EV dell'LVM non più del 2% sopra la v1.1 |
| N6 | Criteri S1–S7 superati: almeno gli stessi della v1.1 (tutti tranne S3) |

Le lingue non esistono nel mercato simulato di base, quindi gli scarti di lingua lì non entrano in gioco. Si verificano con un test dedicato (`tests/`): mercato simulato con 4 lingue europee e scarti noti; lo scarto stimato di ogni lingua deve stare entro ±0,10 in log da quello vero (L1), e l'errore sul valore delle carte non inglesi deve essere più basso che stimandole come carte separate (L2).

Se una condizione non è soddisfatta, la v1.2 non si adotta: si dice quale, e la parte responsabile si toglie o si rivede con una nuova voce nel registro.

## 6. v1.3: indice d'era (registrato il 23 ottobre 2026, prima del codice)

La v1.3 sostituisce la v1.2 solo se, sullo stesso protocollo completo (risultati v1.2 in `results/v1.2/summary.json`):

- valgono le condizioni N1–N6 del §5, con la v1.2 al posto della v1.1;
- **I1 · Indice che segue il mercato.** Per ogni era e ogni settimana di verifica si confronta la variazione su 12 settimane del fattore stimato `F_e` con quella del fattore vero. La pendenza della retta senza intercetta (stimato su vero) misura quanta parte del movimento vero il fattore cattura; la mediana tra ere e semi (modalità A, contaminazione base) deve essere **≥ 0,80**. Nella v1.1/v1.2 era intorno a 0,5 (D15).

Se I1 passa ma una condizione N fallisce, la v1.3 non si adotta e si annota quale.

## 7. v1.4: indice d'era pubblicato (registrato il 23 ottobre 2026, prima del codice)

Il modello delle stime non cambia (v1.2), quindi N1–N6 restano quelli della v1.2. Sui 5 semi di base (modalità A, contaminazione 15%, parametri della v1.2 già calibrati in `results/v1.2/`), per ogni era con un paniere e ogni settimana di verifica (dalla 64ª) si confrontano le variazioni su 12 settimane dell'indice pubblicato (in log) con quelle del fattore vero:

| # | Criterio | Soglia |
|---|---|---|
| P1 | Quota dei movimenti veri catturata: pendenza della retta senza intercetta (indice su vero), mediana tra ere e semi | tra 0,80 e 1,20 |
| P2 | Correlazione tra le variazioni su 12 settimane dell'indice e del fattore vero, mediana tra ere e semi | ≥ 0,80 |

Se un criterio non passa, l'indice non si pubblica come numero ufficiale e si dice quale.

## 8. v1.5: fasce di fiducia e limite allo spostamento senza vendite (registrato il 24 ottobre 2026, prima del codice; D47)

**Limite allo spostamento (L).** Con il limite acceso (±log 3 su β·ΔF dall'ultima stima con vendite), sul protocollo completo (risultati v1.2 in `results/v1.2/summary.json`) devono valere N1–N6 del §5 con la v1.2 al posto della v1.1. Si riporta anche quante stime il limite tocca. Se una condizione non vale, il limite resta spento e si dice quale.

**Fasce di fiducia (T).** Sui 5 semi di base (modalità A, contaminazione 15%), dalle settimane di verifica, per ogni voto di ogni carta già vista, si assegna la fascia come in D47 e si misura l'errore assoluto in log rispetto al valore vero.

| # | Criterio | Soglia |
|---|---|---|
| T1 | Le fasce ordinano l'errore: mediana dell'errore "Vendite fresche" < "Stimato" < "Poco sicuro", in ogni seme | in tutti e 5 i semi |
| T2 | (solo riportato) copertura della forchetta all'80% in ogni fascia | — |

Se T1 non passa, le fasce non si mostrano sul sito e si dice in quale seme l'ordine si rompe.

## 9. v1.6: terza sede "prezzo fisso" (registrato il 24 ottobre 2026, prima del codice; D51)

Lo scarto di sede `o_v` diventa un vettore: eBay (riferimento, 0), case d'asta, vendite a prezzo fisso di altre piattaforme (es. il marketplace di Fanatics Collect). Ogni scarto si stima come in D27, solo dalle carte che hanno vendite in quella sede e in almeno un'altra; il rumore della sede a prezzo fisso è quello di eBay (`σ_e`).

| # | Criterio | Soglia |
|---|---|---|
| V0 | Il mercato simulato di base ha solo eBay e aste: sul protocollo completo le metriche devono restare identiche alla v1.5 (stesso codice per due sedi), quindi N1–N6 | differenza massima 0 su EV, ES, RC, CA |
| V1 | Test dedicato (`tests/`): mercato simulato in cui il 30% delle vendite eBay diventa "prezzo fisso" con uno scarto vero di +0,10 in log; lo scarto stimato dopo 104 settimane | entro ±0,03 da quello vero |
| V2 | (solo riportato) sui dati reali: scarto stimato per le vendite a prezzo fisso di Fanatics e numero di vendite aggiunte | — |

Se V0 o V1 non passano, le vendite a prezzo fisso restano fuori e si dice quale criterio è fallito.

**Esito della v1.6 (24 ottobre 2026): V1 fallito.** Scarto stimato per la sede a prezzo fisso 0,045 contro 0,10 vero. Lo stesso test mostra che anche lo scarto delle aste è sottostimato (0,033 contro circa 0,11 del simulatore: premio 0,06 più copie migliori). Causa: la media corrente dei residui di D27 è distorta verso zero, perché il livello della carta (cammino casuale) assorbe parte dello scarto delle vendite più recenti. Come da regola, le vendite a prezzo fisso restano fuori.

## 9b. v1.6b: scarti di sede gerarchici (registrato il 24 ottobre 2026, prima del codice; D53)

Lo scarto di ogni sede (aste, prezzo fisso) diventa un parametro **di ogni carta** nella stima congiunta, come gli scarti di lingua (D28): priore comune `N(μ_v, s_v²)`, con `μ_v` e `s_v` appresi dalle carte la cui stima ha varianza < metà di `s_v²` (dopo 10 carte; valori iniziali 0 e 0,2; dispersione limitata a [0,03; 0,5]). Una carta senza vendite in una sede usa `μ_v` con la sua dispersione.

| # | Criterio | Soglia |
|---|---|---|
| V1b | Stesso test di V1 (seme 11, 30% delle vendite eBay a prezzo fisso con scarto +0,10) | `μ_fixed` entro ±0,03 da 0,10 |
| V3 | Protocollo completo contro la v1.5 (il trattamento delle aste cambia anche nel simulatore di base) | N1–N6 del §5, con la v1.5 al posto della v1.1 |
| V4 | (solo riportato) `μ_auction` stimato sui 5 semi di base contro il valore vero del simulatore | — |

Se V1b o V3 non passano, la v1.6b non si adotta, le vendite a prezzo fisso restano fuori e si dice quale criterio è fallito.

**Esito della v1.6b (24 ottobre 2026): V1b e V3 superati** (dettagli in `results/v1.6/REPORT.md`). Sui dati reali però 2–6 voci vintage hanno tutte le vendite PSA 10 giudicate anomale, contro 0 con la v1.5: la v1.6b non si usa per il sito finché non passa anche R1 (§10).

## 10. Controllo sui dati reali (registrato il 24 ottobre 2026, dopo l'esito della v1.6b e prima di qualsiasi nuova versione)

Ogni nuova versione, oltre ai criteri sul mercato simulato, deve superare sui dati reali del sito:

| # | Criterio | Soglia |
|---|---|---|
| R1 | Voci (carta e voto) con almeno 2 vendite e **tutte** con probabilità genuina < 0,5 | non più della versione in uso (oggi 0) |

Il criterio non si confronta con un valore vero (non lo conosciamo): serve a fermare i cambi che sul mercato simulato vanno bene ma sui dati veri buttano via interi gruppi di vendite.

## 11. v1.7: scala dei voti per era (registrato il 24 ottobre 2026, prima del codice; D55)

Il priore comune delle distanze tra voti `N(μ_g, s_g²)` diventa **per era**: `μ_eg` e `s_eg` si stimano come oggi, ma separatamente per ogni era, e restano agganciati alla media di tutte le ere con un peso di 10 carte (`μ_eg = (n_e·m_eg + 10·μ_g)/(n_e + 10)`, stesso per la varianza). Così un'era con poche carte parte dal valore comune e se ne stacca quando le sue carte lo giustificano.

Il simulatore riceve un'opzione `vintage_gap` (default 0, quindi il protocollo di base non cambia): aggiunge quel valore alla distanza 10→9 delle sole carte dell'era "wotc".

| # | Criterio | Soglia |
|---|---|---|
| G1 | Test dedicato (seme 13, 120 carte, 104 settimane, nessuna contaminazione, `vintage_gap = 1,5`): `μ` 10→9 appresa per l'era wotc rispetto alla media vera delle sue carte | entro ±0,20 |
| G2 | Stesso test: quota delle vendite PSA 10 genuine delle carte wotc con probabilità genuina < 0,5 | ≤ 10% |
| G3 | (solo riportato) G1 e G2 con la v1.5 | — |
| N | Protocollo completo contro la v1.5 | N1–N6 del §5, con la v1.5 al posto della v1.1 |
| R1 | Dati reali del sito (§10) | nessuna voce con tutte le vendite sotto 0,5 |

**Prezzo fisso.** Le vendite a prezzo fisso di Fanatics entrano nel sito solo con la v1.7 più gli scarti di sede della v1.6b (`venue_gaps=True`), e solo se questa combinazione passa N1–N6 contro la v1.5 sul protocollo completo e R1 sui dati reali con le vendite a prezzo fisso.

## 12. Fase R: confronto sulle vendite vere (registrato il 24 ottobre 2026, prima del codice; D55)

Sulle vendite reali del sito (dopo il livello di identità), con la stessa calibrazione del sito (prime `max(26, W/3)` settimane), ogni metodo stima ogni settimana; per ogni vendita della settimana *w* successiva alla calibrazione si confronta la stima di quella carta e voto a fine settimana *w−1* con il prezzo (in log). Si usano solo le vendite che tutti i metodi sanno stimare. Concorrenti: gli stessi del protocollo (ultima vendita, tcgcharts, PriceCharting, Card Ladder, Slabwise v0).

| # | Criterio | Soglia |
|---|---|---|
| R2 | Errore mediano assoluto sulla vendita successiva, tutte le vendite | LVM più basso di ogni concorrente |
| R3 | Lo stesso per fascia di liquidità della carta (vendite nelle 52 settimane precedenti: ≥ 26, 6–25, ≤ 5) | LVM mai sopra il miglior concorrente di più del 5% |
| R4 | (solo riportato) quota di vendite dentro la forchetta predittiva all'80% dell'LVM (varianza della stima più rumore di vendita e di copia) | — |

È la prima prova sui dati veri (P14): se R2 o R3 non passano lo diciamo nel sito e nel report, senza cambiare soglie.

**Esito della v1.7 (24 ottobre 2026): G1 fallito.** Distanza 10→9 appresa per l'era wotc −1,84 contro −2,22 vera (soglia ±0,20); G2 superato (0% dei PSA 10 genuini sotto 0,5, su 129). G3, v1.5: −0,97 e 3,9%. Causa: il peso di 10 carte verso il valore comune tiene ancora circa il 40% del valore comune quando un'era ha una quindicina di carte ben misurate. La v1.7 non si adotta.

### 11b. v1.7b (registrato il 24 ottobre 2026, prima di rifare il test; D56)

Unica modifica: il peso che lega un'era al valore comune passa da 10 a **2 carte**. Criteri identici al §11 (G1, G2, N, R1, e la stessa regola per il prezzo fisso).

**Esito della v1.7b: G1 fallito** (−1,77 contro −2,22; G2 0%). Il legame non era la causa: le statistiche per era si accumulano a ogni nuova stima della stessa carta, quindi pesano soprattutto le prime stime, ancora schiacciate sul valore comune.

### 11c. v1.7c (registrato il 24 ottobre 2026, prima del test; D57)

Le statistiche per era usano **l'ultima stima di ogni carta** (una carta conta una volta, con la stima più recente tra quelle che fissano bene la distanza), invece di accumulare tutte le stime. Legame 2 carte. Criteri identici al §11. È l'ultimo tentativo in questa sessione: se fallisce, la scala per era resta spenta e se ne riparla con più dati.

**Esito della v1.7c: G1 fallito** (−1,96 contro −2,22, scarto 0,26 oltre la soglia di 0,20; G2 0%). Come stabilito, la scala dei voti per era resta spenta (`era_gaps=False`) e il test resta nel codice come promemoria (atteso fallito). Nota: nel simulatore anche la v1.5 scarta solo il 3,9% dei PSA 10 vintage genuini, quindi il simulatore non riproduce il problema visto sui dati veri: va prima costruito uno scenario che lo riproduca.


## 13. v1.8: punto di partenza della stima dai voti della carta (registrato il 27 ottobre 2026, prima del codice; D67)

**Problema (D65).** Con le vendite di Alt, il controllo R1 trova 3 voci di carte moderne (Mega Charizard X ex PSA 7, Charizard ex 151 giapponese PSA 7 e PSA 8) con tutte le vendite giudicate anomale, anche se sono coerenti tra loro (es. 10 PSA 7 tra 570 e 678 $). La stima di ogni carta parte da due punti: la stima precedente, oppure il valore comune delle distanze tra voti. Da entrambi le vendite di un voto lontano dal valore comune partono come anomale, il loro peso è quasi zero e la distanza di quel voto non si sposta più: la stima si ferma in un massimo locale.

**Modifica (v1.8, un solo cambiamento).** Un terzo punto di partenza, accanto ai due di oggi: il livello dalla mediana delle vendite PSA 10 della carta (se ce ne sono, altrimenti come oggi) e la distanza di ogni voto con almeno 2 vendite dalla mediana delle sue vendite. Il modello, il priore e la funzione obiettivo non cambiano: tra i punti di partenza vince, come oggi, quello con l'obiettivo più alto. Interruttore `gap_start` in `LVMParams` (spento = v1.5 identica).

| # | Criterio | Soglia |
|---|---|---|
| C1 | R1 sui dati reali **con** le vendite Alt (`data/raw/sales_alt.csv`, 4.587 righe) | 0 voci (v1.5: 3) |
| C2 | R1 sui dati reali del sito, senza Alt (`data/raw/sales_all.csv`) | 0 voci, come la v1.5 |
| C3 | Protocollo completo contro la v1.5 (25 lavori di `results/v1.5/`, stessi parametri calibrati) | N1–N6 del §5 con la v1.5 al posto della v1.1 |
| C4 | Fase R (§12) sui dati reali senza Alt | errore mediano sulla vendita successiva non più di 0,2 punti sopra la v1.5 (10,4%); R3 riportato |

Se un criterio non passa, la v1.8 resta spenta e si dice quale.

**Esito della v1.8 (27 ottobre 2026): adottata.** C1 0 voci (v1.5: 3); C2 0 voci; C3 N1–N6 superati (EV −0,11%, ES −0,10%, RC −0,40%, fasce tra −0,27% e +0,04%, CA 78,7%, deal 86,2%, scenario sfavorevole +0,04%, stessi criteri S); C4 10,42% contro 10,40%, R3 fascia bassa ancora non superata (19,1% contro 16,1%). Report in `results/v1.8/REPORT.md`.

## 14. v1.9: scarti di sede gerarchici sopra la v1.8 (registrato il 27 ottobre 2026, prima del test; D70)

**Cosa abbiamo trovato (D69 rivisto).** Con le vendite Alt la fase R sembrava peggiorare (11,2% contro 10,9% di Card Ladder), ma la causa è lo scarto di sede. Lo stimatore della v1.5 (media mobile dei residui, D27) passa da −0,007 a **−0,122** per le aste quando entrano le vendite eBay recenti, mentre il confronto diretto sulle stesse carte, voti e mesi (30 gruppi da metà luglio, vendite pulite) dà eBay sopra le aste di **0,059** in log (mediana; media 0,066). Il valore pubblicato è "una copia tipica venduta su eBay" e veniva confrontato con prezzi d'asta senza aggiungere lo scarto: corretto con lo scarto della sede, l'errore con Alt è 10,53% contro 10,92% di Card Ladder (riportato da `scripts/real_phase_r.py` come `ES_lvm_venue_adjusted`).

**Modifica (v1.9).** La v1.8 con gli scarti di sede gerarchici per carta già scritti e provati nella v1.6b (`venue_gaps=True`, D53), che sul mercato simulato stimavano bene lo scarto (V1b) ma sui dati di allora scartavano le PSA 10 vintage (D54); la v1.8 potrebbe aver tolto quella causa.

| # | Criterio | Soglia |
|---|---|---|
| D1 | R1 sui dati reali con e senza Alt | 0 voci in entrambi |
| D2 | Scarto d'asta appreso sui dati con Alt | tra −0,109 e −0,009 (confronto diretto −0,059 ± 0,05) |
| D3 | Protocollo completo contro la v1.8 | N1–N6 del §5 con la v1.8 al posto della v1.1 |
| D4 | Fase R: errore con lo scarto della sede (`ES_lvm_venue_adjusted`) sui dati con Alt; errore semplice sui dati senza Alt | con Alt sotto ogni concorrente; senza Alt non più di 0,2 punti sopra la v1.8 (10,42%) |

Se passa, il sito usa le vendite Alt con la v1.9. Se no, resta la v1.8 senza Alt e si dice quale criterio manca.

**Esito della v1.9 (27 ottobre 2026): adottata.** D1 0 voci con e senza Alt; D2 scarto d'asta −0,074 (soglia −0,109…−0,009); D3 N1–N6 contro la v1.8 superati (EV +0,06%, ES +0,15%, RC −0,34%, fasce fino a +0,74%, CA 78,8%, deal 86,1%, scenario sfavorevole +0,21%, stessi criteri S); D4 con Alt 10,77% con lo scarto di sede (10,79% senza) contro 10,92% di Card Ladder, senza Alt 10,41%. R3 resta non superato nella fascia bassa (19,1% contro 16,1%). Copertura della forchetta predittiva (R4) 85,7% con Alt.

## 15. v1.10: finestra delle vendite con una quota per voto (registrato il 27 ottobre 2026, prima del codice; D78)

**Problema.** Con le vendite tcgcharts alcune carte moderne hanno migliaia di vendite in 90 giorni. Ogni carta tiene solo le ultime 80 osservazioni (`max_obs`): restano quasi solo PSA 10 e 9, le vendite dei voti bassi escono dalla finestra e quel voto torna al valore comune delle distanze, che per le carte moderne è sbagliato (D65). Con la v1.9 su questi dati, 6 voci con almeno 5 vendite negli ultimi 90 giorni hanno un valore lontano più di 0,5 in log dalla mediana delle proprie vendite (es. Mega Charizard X ex PSA 7: 71 $ contro una mediana di 635 $ su 9 vendite).

**Modifica (v1.10, un solo cambiamento).** La finestra di ogni carta tiene le ultime 80 osservazioni **più** le ultime 15 di ogni voto (unione). Parametro `grade_keep` (0 = v1.9).

| # | Criterio | Soglia |
|---|---|---|
| E1 | R1 sui dati reali con tcgcharts (`data/raw/sales_tc.csv`) | 0 voci |
| E2 | Voci con almeno 5 vendite negli ultimi 90 giorni e valore a più di 0,5 in log dalla loro mediana | 0 (v1.9: 6) |
| E3 | Protocollo completo contro la v1.9 | N1–N6 del §5 con la v1.9 al posto della v1.1 |
| E4 | Fase R con lo scarto della sede, dati con tcgcharts | LVM sotto ogni concorrente e non più di 0,2 punti sopra la v1.9 (7,32%) |

**Esito (27 ottobre 2026): v1.10 non adottata.**

| # | v1.9 | v1.10 | Superato |
|---|---|---|---|
| E1 | 0 su 190 | 0 su 202 | sì |
| E2 | 8 voci | 2 voci | **no** |
| E3 | | non eseguito: E2 già decide | |
| E4 | 7,32% (tcgcharts 7,55%) | 7,26%; copertura 80,2% | sì |

La quota per voto risolve le 6 voci dei voti bassi delle carte moderne (es. Mega Charizard X ex PSA 7 da 71 $ a vicino alla mediana di 635 $). Le 2 voci rimaste non dipendono dalla finestra (sono uguali con la v1.9): Pikachu Base Set shadowless PSA 10 (1.181 $ contro una mediana di 2.205 $ su 6 vendite) e Machamp Base Set 1ª edizione PSA 9 (1.359 $ contro 252 $ su 5). Sono stampe varianti che il sito non mostra, ma il criterio registrato vale per tutte le voci e non si cambia dopo il risultato. Correzione: nella registrazione la v1.9 era indicata con 6 voci; il controllo completo, che conta anche le varianti, ne trova 8.

**Seconda prova, dopo la correzione delle stampe (D81), stessi criteri e soglie: v1.10 adottata.**

| # | v1.9 | v1.10 | Superato |
|---|---|---|---|
| E1 | 0 su 202 | 0 su 214 | sì |
| E2 | 6 voci | 0 voci | sì |
| E3 | | N1: EV −0,32%, ES +0,07%, RC −1,15%; N2: ogni fascia migliore (fino a −1,99%); N3: CA 78,7%; N4: deal 85,6%; N5: scenario sfavorevole −0,35%; N6: S1, S2, S4–S7 come la v1.9 | sì |
| E4 | 7,26% | 7,21% contro 7,49% di tcgcharts (miglior concorrente); copertura 81,0% | sì |

Fascia bassa ancora dietro (R3: 17,6% contro 14,2%). Risultati in `results/v1.10/` e `results/real/phase_r_v110_d81.json`.

## 16. v1.11: forchetta tarata sulla copertura (registrato il 28 ottobre 2026, prima del codice; D87)

**Problema (D84–D86).** Con lo storico tcgcharts la calibrazione sceglie rumori di vendita e di copia grandi (σ_e 0,15, il massimo della griglia; σ_q 0,07) perché poche vendite sono molto lontane dal prezzo tipico. La forchetta predittiva all'80% ne contiene l'87,5%: troppo larga per le vendite tipiche.

**Modifica (v1.11, un solo cambiamento).** Dopo la calibrazione attuale, i tre rumori (σ_e, σ_a, σ_q) si moltiplicano per un fattore k della griglia 0,5 · 0,6 · … · 1,2, scelto perché la forchetta predittiva all'80% contenga la vendita successiva il più vicino possibile all'80% **nelle settimane di calibrazione** (dopo il riscaldamento), mai nelle settimane di prova. A parità di distanza vince il k più vicino a 1. Parametro `coverage_fit` della calibrazione (spento = v1.10). Sul mercato simulato il fattore si sceglie allo stesso modo sulle prime 52 settimane di ogni prova.

| # | Criterio | Soglia |
|---|---|---|
| F1 | R1 sui dati con storico dal luglio 2022 (`sales_hist`) e sui 90 giorni (`sales_tc`) | 0 voci |
| F2 | Voci con almeno 5 vendite negli ultimi 90 giorni a più di 0,5 in log dalla loro mediana, stessi dati | 0 |
| F3 | Fase R con lo scarto di sede su `sales_hist` | LVM sotto ogni concorrente e copertura R4 tra 75% e 85% |
| F4 | Fase R con lo scarto di sede su `sales_tc` (dati del sito di oggi) | non più di 0,2 punti sopra la v1.10 (7,21%) e copertura R4 tra 75% e 85% |
| F5 | Protocollo completo sul mercato simulato contro la v1.10 | N1–N6 del §5 con la v1.10 al posto della v1.1 |

Se passa, il sito usa la v1.11 e lo storico dal luglio 2022. Se no, resta la v1.10 sui 90 giorni.

**Esito (30 ottobre 2026): v1.11 non adottata.**

| # | v1.10 | v1.11 | Superato |
|---|---|---|---|
| F1 | 0 / 0 | 0 su 214 (`sales_tc`), 0 su 216 (`sales_hist`) | sì |
| F2 | 0 / 0 | 0 / 0 | sì |
| F3 | 6,87%, R4 87,5% | k = 1,0 (copertura in calibrazione 79,0%): 6,87% contro 6,90% di tcgcharts, R4 87,5% | **no** (copertura) |
| F4 | 7,21%, R4 81,0% | k = 1,2: 7,18%, R4 84,7% | sì |
| F5 | | N1: EV +0,34%, ES +0,35%, RC +0,09%; N2 fasce fino a +1,84%; N3 CA 82,8%; N4 deal 86,5%; **N5 scenario sfavorevole +3,01%**; N6 S1, S2, S4–S7 | **no** (N5) |

Il fattore tarato sulle settimane di calibrazione non risolve il problema: sullo storico la forchetta copre già l'80% nel periodo di calibrazione (k = 1,0), e diventa troppo larga solo dopo, cioè le vendite recenti oscillano meno di quelle del 2022–2023. Sul mercato simulato le prime settimane coprono meno dell'80% e il fattore sale quasi sempre a 1,2, peggiorando lo scenario sfavorevole.

## 17. v1.12: rumore che cambia nel tempo (registrato il 30 ottobre 2026, prima del codice; D90)

**Problema (D88).** Sullo storico la forchetta copre l'80% nel periodo di calibrazione ma l'87,5% dopo: le vendite recenti oscillano meno di quelle del 2022–2023, e il motore usa un rumore fisso.

**Modifica (v1.12, un solo cambiamento).** Un fattore κ_t moltiplica le varianze dei rumori di vendita e di copia (σ_e², σ_a², σ_q²). Parte da 1; ogni settimana con almeno 20 vendite credibili (probabilità di genuinità > 0,8) si misura il rapporto robusto r = mediana(residuo² / varianza prevista) / 0,455 (0,455 è la mediana di un χ² a 1 grado) e si aggiorna κ_t ← κ_{t−1} · r^λ, con λ da un'emivita di 13 settimane; κ_t resta tra 0,25 e 2,25. Il residuo di ogni vendita è calcolato con le stime della settimana prima (mai con la vendita stessa). Parametro `vol_halflife` (0 = v1.10). La calibrazione non cambia.

| # | Criterio | Soglia |
|---|---|---|
| G1 | R1 su `sales_hist` e `sales_tc` | 0 voci |
| G2 | Voci con almeno 5 vendite negli ultimi 90 giorni a più di 0,5 in log dalla loro mediana, stessi dati | 0 |
| G3 | Fase R con lo scarto di sede su `sales_hist` | LVM sotto ogni concorrente e copertura R4 tra 75% e 85% |
| G4 | Fase R con lo scarto di sede su `sales_tc` | non più di 0,2 punti sopra la v1.10 (7,21%) e copertura R4 tra 75% e 85% |
| G5 | Protocollo completo sul mercato simulato contro la v1.10 | N1–N6 del §5 con la v1.10 al posto della v1.1 |

Solo riportato (idea delle prove su finestre mobili): errore e copertura della fase R trimestre per trimestre, LVM contro il miglior concorrente.

Se passa, il sito usa la v1.12 e lo storico dal luglio 2022. Se no, resta la v1.10.

**Esito (30 ottobre 2026): v1.12 non adottata.**

| # | v1.10 | v1.12 | Superato |
|---|---|---|---|
| G1 | 0 / 0 | 0 su 214 (`sales_tc`); **1 su 216** (`sales_hist`: Suicune Neo Revelation 1ª ed. PSA 10 sotto la PSA 9) | **no** |
| G2 | 0 / 0 | 0 / 0 | sì |
| G3 | 6,87%, R4 87,5% | 6,73% contro 6,90% di tcgcharts; **R4 71,9%** | **no** (copertura) |
| G4 | 7,21%, R4 81,0% | 7,22%, R4 80,8% | sì |
| G5 | | N1: EV −0,19%, ES +0,17%, RC −0,78%; N2 fasce fino a +0,35%; N3 CA 79,0%; N4 deal 86,6%; N5 −0,03%; N6 S1, S2, S4–S7 | sì |

Trimestre per trimestre (solo riportato): sullo storico la v1.10 copre tra l'83% e il 90% in ogni trimestre; la v1.12 tra il 66% e il 76%, perché κ scende fino al minimo 0,25. Il rapporto basato sulla mediana dei residui misura il centro della distribuzione, che con code pesanti è molto più stretto: corregge troppo. L'errore della v1.12 è il più basso mai misurato sullo storico, ma il vantaggio su tcgcharts trimestre per trimestre è piccolo e non costante (in 3 trimestri su 12 tcgcharts è avanti o pari).

## 18. Prove più severe, per ogni versione registrata dopo il 30 ottobre 2026 (D92)

1. **Incertezza dei confronti sulle vendite vere.** Ogni differenza di errore mediano tra l'LVM e un concorrente si riporta con un intervallo al 95% da bootstrap per carta (si ricampionano carte intere, perché le vendite della stessa carta non sono indipendenti; `slabwise/stats.py`). "Meglio" vuol dire intervallo tutto sotto zero; "non peggio" vuol dire estremo superiore non oltre +0,2 punti.
2. **Periodo tenuto da parte (prova prospettica).** Le vendite avvenute dopo il 30 ottobre 2026 non si usano per scegliere né per correggere versioni. Una versione che passa le prove sui dati vecchi si adotta solo dopo averle ripassate su queste vendite nuove, appena sono almeno 2.000, con gli stessi criteri registrati.
3. **Mercato simulato su larga scala.** Oltre alle 23 prove del §5, un pannello di 40 mercati (30 di base e 10 sfavorevoli, semi 101–130 e 101–110) con la versione adottata; ogni nuova versione si confronta seme per seme. N1 e N5 si giudicano anche con l'intervallo al 95% della differenza media tra semi.

Primo uso (solo riportato, v1.10 sui 90 giorni): errore LVM meno tcgcharts −0,27 punti, intervallo [−0,55; −0,11]: il vantaggio è reale anche se piccolo. Fascia con poche vendite: +2,2 punti, intervallo [−3,4; +6,1]: non si può dire né che siamo peggio né che siamo meglio.

## 19. v1.13: scala dei voti delle stampe varianti dalla carta base (registrato il 30 ottobre 2026, prima del codice; D94)

**Problema (D92).** Una stampa variante (1ª edizione, shadowless, guance rosse/gialle) è stimata come una carta a sé; con poche vendite la sua scala dei voti parte dalla media dell'era, mentre la carta base della stessa illustrazione la conosce molto meglio (es. Alakazam shadowless PSA 10 stimato circa 1.400 $, venduto 6.600 $).

**Modifica (v1.13, un solo cambiamento).** Per una variante (`carta/variante`) la scala dei voti parte da quella stimata per la carta base: media = distanze 9, 8, 7 della base, dispersione = incertezza della base più 0,25 in log (`variant_sd`). Se la base non ha ancora una stima, resta la scala dell'era. Le carte base non cambiano. Parametro `variant_gaps` (spento = v1.10). Sul mercato simulato non ci sono varianti: il codice nuovo non entra mai e il risultato è identico alla v1.10 (verificato su un mercato invece di ripetere le 23 prove).

| # | Criterio (dati `sales_tc`; regole del §18) | Soglia |
|---|---|---|
| V1 | R1 | 0 voci |
| V2 | Voci con almeno 5 vendite negli ultimi 90 giorni a più di 0,5 in log dalla loro mediana | 0 |
| V3 | Errore mediano con scarto di sede sulle vendite delle varianti, v1.13 meno v1.10 | intervallo al 95% tutto sotto zero |
| V4 | Errore mediano con scarto di sede su tutte le vendite, v1.13 meno v1.10 | estremo superiore ≤ +0,2 punti |
| V5 | Copertura R4 | tra 75% e 85% |
| V6 | Prova prospettica: V1–V5 sulle vendite dopo il 30 ottobre, appena sono almeno 2.000 | come sopra |

**Esito (30 ottobre 2026): v1.13 non adottata.** V1 0 voci, V2 0 voci, V4 −0,01 punti [−0,04; +0,03], V5 copertura 80,9%: superati. **V3 no**: sulle 876 vendite di varianti l'errore mediano va da 15,70% a 15,82%, intervallo [−1,04; +0,96]. La modifica corregge proprio i casi per cui era pensata (prime vendite PSA 10 di una variante: Alakazam shadowless da 6,95 a 8,37 in log contro 8,50 venduto; Mewtwo shadowless da 7,02 a 8,31 contro 8,45), e le vendite sbagliate di più del 50% scendono da 100 a 84 (solo riportato), ma sono poche e la mediana non le vede. Il resto dell'errore sulle varianti è un ritardo della PSA 10 di carte come Machamp 1ª edizione, che la scala della carta base non spiega.

## 20. v1.14: scala dei voti a gradini, informata dalle popolazioni PSA (registrato il 30 ottobre 2026, prima del codice; D101)

**Problema (D98).** Sei stime sono a più di 2 volte dalle proprie vendite recenti. Diagnosi sul modello: in tutte le vendite del voto sbagliato hanno credibilità 0. (a) PSA 7 moderne: la carta ha gradini 10→9 e 9→8 piatti (es. Umbreon VMAX −0,64 e −0,17 in log), ma la distanza della PSA 7 parte dalla media comune (−2,89) perché le distanze 9, 8, 7 hanno priori indipendenti; la vendita vera a 1.678 $ sembra impossibile. (b) PSA 10 vintage rarissime (Lugia Neo Genesis, Dragonite Fossil): il gradino 9→10 comune (circa ×5) è troppo piccolo per carte con pochissime PSA 10 rispetto alle PSA 9.

**Modifica (v1.14, la priore della scala dei voti; due ingredienti provati anche da soli, solo riportato).**
1. `step_prior`: la priore non è più su tre distanze indipendenti ma sui tre gradini (10→9, 9→8, 8→7), indipendenti tra loro; le distanze sono le somme dei gradini, quindi una carta con gradini alti piatti ha anche la PSA 7 vicina. Media e dispersione di ogni gradino si imparano dalle carte che lo misurano bene (ultima stima di ogni carta), come le altre priori gerarchiche.
2. `pop_steps`: la media di ogni gradino dipende dal rapporto tra le popolazioni PSA dei due voti, x = log(pop voto basso / pop voto alto), con una regressione pesata sulle carte che misurano bene il gradino (almeno 8 carte con popolazione, altrimenti nessun effetto). Popolazioni da tcgcharts (D76).

**Mercato simulato con popolazioni.** Le popolazioni esistono già nel simulatore ma non dicono nulla sui prezzi (dipendono solo dalla liquidità): sono lo scenario "popolazioni inutili". Si aggiunge lo scenario "popolazioni utili" (`pop_gap`, 0 = come prima): il gradino 10→9 vero aumenta di 0,3 · (x − media di x). Nessun numero casuale in più, quindi con `pop_gap = 0` il mercato resta identico.

| # | Criterio (regole del §18) | Soglia |
|---|---|---|
| L1 | R1 su `sales_tc` | 0 voci |
| L2 | E2 su `sales_tc` | 0 voci |
| L3 | Stime a più di 2 volte dalla mediana delle proprie vendite delle ultime 13 settimane (regola D98), sito ricostruito con `sales_all` | al massimo 1 (v1.10: 6) |
| L4 | Fase R con scarto di sede su `sales_tc`: v1.14 meno v1.10; LVM meno il miglior concorrente | estremo superiore ≤ +0,2 punti; intervallo tutto sotto zero |
| L5 | Copertura R4 su `sales_tc` | tra 75% e 85% |
| L6 | Popolazioni inutili: le 23 prove del §5 contro la v1.10 | N1–N6 |
| L7 | Popolazioni utili: 10 mercati (semi 101–110, parametri del pannello v1.10), v1.14 e v1.10 sugli stessi mercati | EV medio più basso, intervallo al 95% tra semi tutto sotto zero; CA tra 75% e 85% |
| L8 | Prova prospettica: L1, L4 (solo contro la v1.10) e L5 sulle vendite dopo il 30 ottobre, appena sono almeno 2.000 | come sopra |

**Esito provvisorio (30 ottobre 2026): L1–L7 superati, manca L8.** L1 0 voci; L2 0 voci; L3 0 stime fuori di 2 volte (v1.10: 6; solo gradini 1); L4 −0,04 punti [−0,11; +0,05] contro la v1.10 e −0,31 punti [−0,59; −0,13] contro tcgcharts; L5 copertura 81,1%; L6 N1 EV −3,08%, ES +0,09%, RC −0,13%, N2 fasce tra −4,5% e +1,0%, N3 CA 79,5%, N4 deal 85,8%, N5 −4,14%, N6 come la v1.10; L7 EV 0,0557 → 0,0545 (−0,0013, intervallo [−0,0013; −0,0012]), meglio in 10 mercati su 10, CA 77,8%. Solo riportato: fascia con poche vendite da 17,6% a 15,6% (miglior concorrente 14,2%). La v1.14 si adotta solo dopo L8, sulle vendite dopo il 30 ottobre.

**Cambio di regola per la v1.14 (D103, prima di vedere L8).** Su richiesta di Oscar la v1.14 si adotta subito, con L1–L7 superati; L8 resta obbligatoria e si esegue appena ci sono 2.000 vendite dopo il 30 ottobre. Se L8 non passa, il sito torna alla v1.10 (`step_prior` e `pop_steps` False) nello stesso giorno.

## 21. Previsioni a 1, 3 e 6 mesi (registrato il 1° novembre 2026, prima del codice; D106)

**Cosa si pubblica.** Per ogni carta e voto, oltre al valore di oggi, l'intervallo all'80% tra 4, 13 e 26 settimane. Il motore non prevede la direzione (il valore centrale è quello di oggi spostato dal fattore d'era con la sua deriva stimata, che la v1.3 ha mostrato inutile: D36): misura il **rischio**, cioè quanto può muoversi. Varianza a h settimane = varianza di oggi + h·(q_c + varianza del fattore d'era per settimana · β_c²) + rumore di vendita e di copia, come la forchetta predittiva di R4.

| # | Criterio (fase R sulle vendite vere, `sales_tc`, regole del §18) | Soglia |
|---|---|---|
| P1 | Per h = 4, 13, 26: quota delle vendite avvenute tra h−2 e h+2 settimane dopo la stima che cadono nell'intervallo all'80% previsto per h | tra 75% e 85% per ogni h |
| P2 | Stesso confronto, errore mediano della previsione contro "ultima vendita" e "mediana di tcgcharts" a parità di orizzonte | non peggiore di nessuno dei due (estremo superiore dell'intervallo al 95% ≤ 0) |
| P3 | Larghezza mediana dell'intervallo a 13 settimane | riportata (deve crescere con h) |

Se P1 non passa per un orizzonte, quell'orizzonte non si pubblica. Le previsioni entrano nell'istantanea sigillata (D105) e la pagella le confronta con le vendite quando arriva la loro data.

**Esito (1° novembre 2026): previsioni non pubblicate.** Su `sales_tc`, motore v1.14. P1 non superato a nessun orizzonte: copertura 91,6% a 4 settimane, 93,1% a 13, 89,5% a 26 (intervalli troppo larghi; larghezza mediana a 13 settimane ±77%). P2 superato a tutti: errore mediano 10,1% / 18,1% / 32,6% contro ultima vendita 12,0% / 21,4% / 36,1% e mediana tcgcharts 10,6% / 21,2% / 37,7%, intervalli tutti sotto zero. La varianza di deriva (q_L, τ_f) è calibrata per il valore di oggi, non per l'orizzonte: la prossima versione delle previsioni va registrata con una deriva tarata sugli orizzonti.

## 22. v1.15: gradini dalle code pesanti e popolazioni delle varianti (registrato il 2 novembre 2026, prima del codice; D124)

**Problema (D121, D123).** Nelle carte con una scala dei voti molto ripida il motore giudica anomale vendite vere e coerenti tra loro. Diagnosi sui dati del 2 novembre con le vendite d'asta da tcgcharts (`SLABWISE_TC_AUCTIONS=1`): Lugia Neo Genesis 1ª edizione, priore del gradino 10→9 −1,85 in log (×6,4) con dispersione 0,31; le tre vendite PSA 10 vere (360.000, 514.080, 654.000 $) contro un PSA 9 intorno a 17.000 $ chiedono circa −3,2 (×24–38), cioè 4,3 dispersioni: il motore mette il PSA 10 a 108.862 $ e dà credibilità 0 a tutte e tre (R1). Stessa cosa per base2-11/1st (E2) e per le Gold Star fermate il 2 novembre (PSA 7–9 stimati 2–3 volte sopra le proprie vendite). Due cause: (a) la priore normale sui gradini non lascia mai andare, anche contro più vendite coerenti; (b) le stampe varianti (1ª edizione, shadowless) non hanno popolazioni, quindi non ricevono la pendenza delle popolazioni della v1.14 e partono dal gradino medio.

**Modifica (v1.15; i due ingredienti provati anche da soli, solo riportato).**
1. `step_t` = 4: la priore di ogni gradino diventa una t di Student con 4 gradi di libertà, stessa media e stessa scala della v1.14. Nell'IRLS la precisione del gradino k si moltiplica per (ν+1)/(ν+z_k²), con z_k lo scarto standardizzato del gradino stimato; la penalità nella scelta tra i punti di partenza è (ν+1)/2·log(1+z_k²/ν). Con poche vendite resta come la v1.14; con più vendite coerenti lontane dalla priore la priore cede.
2. `variant_pops`: una stampa variante usa i rapporti tra le popolazioni della sua carta base per la pendenza dei gradini.

| # | Criterio (regole del §18) | Soglia |
|---|---|---|
| S1 | R1 su `sales_all` ricostruito oggi, con e senza vendite d'asta da tcgcharts | 0 voci in entrambi |
| S2 | E2 sugli stessi due insiemi | non più voci della v1.14 (oggi 1, base2-11/1st) |
| S3 | Fase R con scarto di sede su `sales_tc`: v1.15 meno v1.14 | estremo superiore dell'intervallo al 95% ≤ +0,2 punti |
| S4 | Copertura R4 su `sales_tc` | tra 75% e 85% |
| S5 | Mercato simulato: le 23 prove del §5 contro la v1.14 | N1–N6 |
| S6 | Prova prospettica: S1, S3 e S4 sulle vendite dopo il 2 novembre, appena sono almeno 2.000 | come sopra |

Solo riportato: le carte EX e Gold Star fermate il 2 novembre (ex13-16, ex13-103, ex14-99, ex14-100, ex15-101) rifatte passare dal controllo d'ingresso (§15) con la v1.15. Se S1–S5 passano, la v1.15 si adotta e S6 diventa obbligatoria come L8 per la v1.14; le vendite d'asta da tcgcharts si accendono solo se S1 passa con loro.

**Esito (2 novembre 2026): S1–S5 superati, la v1.15 si adotta; manca S6.** S1 R1 0 voci senza vendite d'asta e 0 con (v1.14: 0 e 1, neo1-9/1st PSA 10); S2 E2 1 voce in entrambi (base2-11/1st PSA 9, come la v1.14); S3 fase R su `sales_tc` (15.471 vendite), v1.15 meno v1.14 +0,03 punti [−0,08; +0,07] (soglia +0,2); S4 copertura R4 82,8%; S5 sui 23 lavori simulati: N1 EV 0,0558 contro 0,0557, ES 0,0830 contro 0,0831, RC 0,0639 contro 0,0643; N2 fasce entro +0,2%; N3 CA 79,4%; N4 deal 86,1%; N5 scenario sfavorevole 0,0666 contro 0,0664; N6 come la v1.14 (S3 non superato da entrambe). Solo riportato: le cinque carte EX fermate il 2 novembre restano fuori anche con la v1.15. Diagnosi: non è la scala dei voti. Le loro vendite sono raddoppiate nelle ultime 4–6 settimane (es. Alakazam ☆ PSA 7 da 3.200–4.000 $ a 6.500–9.000 $), il motore segue i prezzi recenti e E2 confronta con la mediana di 90 giorni, che il rialzo rende vecchia. Proposta a Oscar, non applicata (D125).

**S6 annullata (9 novembre 2026, D240):** la v1.15 è stata sostituita dalla v1.20 (D210) prima che le vendite dopo il 2 novembre bastassero; vale la verifica prospettica Y7 del §37.

## 23. Controllo d'ingresso E2 sulle vendite recenti (registrato il 2 novembre 2026, prima del codice; D125, ok di Oscar)

**Problema (D125).** E2 (§15) confronta la stima di oggi con la mediana delle vendite degli ultimi 90 giorni. Quando il prezzo di una carta cambia molto nel periodo (Gold Star EX, raddoppiate in ottobre) la mediana è vecchia e il controllo ferma una stima che segue i prezzi recenti.

**Modifica (E2r).** Per ogni voce con almeno 5 vendite negli ultimi 90 giorni, riferimento = mediana delle vendite degli ultimi 30 giorni se sono almeno 5, altrimenti delle ultime 5 vendite del voto; la voce è segnalata se la stima è a più di 0,5 in log dal riferimento. Stessa soglia, stesse vendite pulite.

| # | Criterio | Soglia |
|---|---|---|
| G1 | E2r sul catalogo di oggi, motore v1.15, `sales_all` di oggi | non più voci di E2 (oggi 1) |
| G2 | Sensibilità: con il motore v1.10 (`step_prior`, `pop_steps`, `step_t` spenti), che sbagliava davvero le PSA 7 moderne e le PSA 10 vintage rare (D98), E2r segnala almeno l'80% delle voci che segnala E2 | ≥ 80% |

Solo riportato: le cinque carte EX fermate il 2 novembre rifatte passare con E2r. Se G1 e G2 passano, E2r sostituisce E2 nel controllo d'ingresso delle carte nuove (`add_cards.py`, `add_batch.py`); E2 resta stampato per confronto.

**Esito (2 novembre 2026): G1 e G2 superati, E2r adottato.** G1 E2r 1 voce come E2 (base2-11/1st PSA 9). G2 con il motore v1.10 E2 segnala 1 voce ed E2r la stessa (100%; prova debole: sui dati di oggi la v1.10 sbaglia una sola voce). Solo riportato: con E2r entrano Mew ☆ δ, Mewtwo ☆, Celebi ☆ e Rayquaza δ; Alakazam ☆ resta fuori (PSA 9 stimato 20.579 $ contro 7.000 $ delle vendite recenti).

## 24. Quanto si muove: volatilità e peggior calo (registrato il 3 novembre 2026, prima del codice; D127)

**Cosa si pubblica.** Per ogni carta e voto con vendite proprie e almeno 26 settimane di stime: (a) **quanto si muove**, la deviazione standard delle variazioni a 4 settimane (in log) della stima settimanale del motore nelle ultime 52 settimane, mostrata come ±x% al mese; (b) il **peggior calo**, la discesa massima dal punto più alto nelle ultime 52 settimane. Livelli in parole, fissati ora: *Ferma* sotto il 3%, *Tranquilla* 3–6%, *Mossa* 6–12%, *Agitata* 12–20%, *Ballerina* oltre il 20%. Per ogni serie le stesse due misure sull'indice. È il passato, non una previsione: il sito lo dice.

| # | Criterio (vendite vere, `sales_all` di oggi, motore adottato) | Soglia |
|---|---|---|
| V1 | La volatilità misurata sulle settimane da W−78 a W−26 ordina le voci come i movimenti delle 26 settimane dopo (media dei valori assoluti delle variazioni a 4 settimane): correlazione di Spearman tra le voci con almeno 26 settimane in entrambi i periodi | ≥ 0,30 |
| V2 | Movimento mediano delle 26 settimane dopo nel terzo più volatile contro il terzo meno volatile | almeno 1,5 volte |
| V3 | Correlazione di Spearman tra volatilità e larghezza della forchetta di oggi | riportata (deve dire una cosa diversa dall'incertezza) |

Se V1 o V2 non passano, la volatilità non si pubblica.

**Esito (3 novembre 2026): V1 e V2 non superati, la volatilità non si pubblica.** 208 voci: V1 Spearman 0,085 (soglia 0,30); V2 1,10 volte (soglia 1,5); V3 0,21 (riportato). Come si è mossa la stima nell'ultimo anno non dice quasi niente di come si muoverà nei sei mesi dopo.

**§24b, seconda prova registrata prima di eseguirla (3 novembre 2026).** Stessa domanda su un orizzonte più lungo: volatilità = deviazione standard delle variazioni a 13 settimane, misurata sulle settimane da W−130 a W−26; movimento dopo = valore assoluto della variazione tra W−26 e W−13 e tra W−13 e l'ultima settimana (media dei due). Stesse soglie V1 ≥ 0,30 e V2 ≥ 1,5 volte. Se non passa, la volatilità per carta non si pubblica e la proposta si chiude.

**Esito §24b (3 novembre 2026): non superato.** 208 voci: V1 Spearman 0,115; V2 1,09 volte. La volatilità per carta non si pubblica; la proposta è chiusa (D127).

## 25. v1.16: rumore tarato sulla copertura delle vendite recenti, e lo storico lungo nei prezzi (registrato il 3 novembre 2026, prima del codice; D128)

**Problema (D86, D88, D91).** Con lo storico lungo di tcgcharts (vendite dal luglio 2022) la forchetta all'80% contiene l'87,5% delle vendite: le vendite recenti oscillano meno di quelle del 2022–2023, ma il rumore resta quello calibrato sugli anni vecchi. La v1.12 lo faceva seguire con la mediana dei residui delle sole vendite credibili, che con code pesanti scende troppo (copertura 71,9%). D91 indica la strada: puntare direttamente alla copertura.

**Modifica (v1.16, `cov_halflife` = 13).** Ogni settimana, su tutte le vendite della settimana (anche quelle poco credibili, come conta R4), si misura il quantile 80% di |residuo| / deviazione standard prevista; il fattore sui rumori κ si moltiplica per (quantile / 1,2816)², con mezza vita 13 settimane (κ ← κ · rapporto^λ), limitato a [0,25; 2,25]. Usa solo vendite passate. Senza storico (90 giorni) deve cambiare poco.

| # | Criterio (regole del §18) | Soglia |
|---|---|---|
| K1 | R1 su `sales_all` di oggi con e senza storico (`SLABWISE_TC_HISTORY=1`) | 0 voci in entrambi |
| K2 | E2r sugli stessi due insiemi | non più voci della v1.15 |
| K3 | Con lo storico: fase R, LVM contro il miglior concorrente; copertura R4 | intervallo al 95% tutto sotto zero; R4 tra 75% e 85% |
| K4 | Senza storico (`sales_tc`): v1.16 meno v1.15; copertura R4 | estremo superiore ≤ +0,2 punti; R4 tra 75% e 85% |
| K5 | Mercato simulato: le 23 prove contro la v1.15 | N1–N6 |
| K6 | Periodo tenuto da parte: con lo storico, copertura R4 sulle sole vendite dopo il 1° settembre 2026 | tra 75% e 85% |

Se K1–K6 passano, la v1.16 si adotta e lo storico lungo entra nei prezzi; prova prospettica sulle vendite dopo il 3 novembre come per le versioni precedenti.

## 26. Indice: una carta, un voto nel paniere (registrato il 3 novembre 2026, prima del codice; D130)

**Problema (Oscar).** Il paniere dell'indice (v1.4) prende le 10 combinazioni carta e voto più vendute: la stessa carta può entrare due o tre volte con voti diversi (es. Dragonite Fossil PSA 7 e PSA 8), quindi pesa doppio o triplo e i suoi movimenti, molto legati tra un voto e l'altro, contano più di quelli delle altre carte.

**Modifica (`one_per_card`).** Al ribilanciamento, per ogni carta resta solo il suo voto più venduto (con le stesse regole: almeno 6 vendite credibili nelle 13 settimane); poi le 10 carte più vendute. Pesi uguali, concatenamento e base comune come prima.

| # | Criterio (§7, 5 semi del mercato simulato, parametri della v1.2) | Soglia |
|---|---|---|
| P1' | Quota dei movimenti veri a 12 settimane catturata, mediana tra ere e semi | tra 0,80 e 1,20 |
| P2' | Correlazione con i movimenti veri, mediana tra ere e semi | ≥ 0,80, e non più di 0,03 sotto la v1.4 sugli stessi semi |

Se passano, il sito usa il nuovo paniere; la pagina di ogni indice mostra le carte (una riga per carta) e il voto usato.

## 27. Storia degli indici ricostruita con lo storico lungo (registrato il 3 novembre 2026, prima del codice; D138)

**Idea.** Lo storico lungo (vendite dal 2016) non entra nei prezzi (D128). Qui serve solo a raccontare il passato degli indici: motore e indici (v1.4 con i gruppi di D136) girano sulle vendite con lo storico; la serie ricostruita di ogni indice si scala perché valga 100 nella settimana di base dell'indice pubblicato, e si mostra solo prima di quella settimana. Prezzi e indice pubblicato restano identici.

**Paniere minimo (regola, non criterio).** La storia di un indice parte dalla prima revisione in cui il paniere ha almeno 5 voci (indici d'era e di set) o almeno 15 (indice generale).

| # | Criterio | Soglia |
|---|---|---|
| H1 | Mercato simulato, 5 semi del §7 (`results/index_seedN.json`), settimane 38–63 (dati ancora scarsi, prima del periodo del §7): quota dei movimenti veri a 12 settimane catturata, mediana tra ere e semi; correlazione, mediana | quota tra 0,70 e 1,30; correlazione ≥ 0,70 |
| H2 | Vendite vere ripetute dello stesso cert (archivio delle case d'asta), coppie consecutive nello stesso voto, entrambe prima della base e dopo l'inizio della storia del loro indice d'era: retta Δlog prezzo su Δlog indice | pendenza tra 0,70 e 1,30, con intervallo al 95% (bootstrap per carta) sopra 0,30 |
| H3 | Stesse coppie: errore quadratico medio di Δlog prezzo corretto con l'indice contro senza indice (Δlog prezzo meno la sua media) | almeno il 10% in meno |
| H4 | Coerenza: dalla base a oggi, correlazione tra le variazioni a 4 settimane dell'indice ricostruito e di quello pubblicato, mediana tra gli indici pubblicati | ≥ 0,80 |

Se H1–H4 passano, il sito mostra la storia ricostruita con un tratto distinto e la scritta "ricostruito con le vendite passate". Se uno non passa, non si mostra e si dice quale. H2–H3 usano vendite che il motore ha visto: sono una prova di coerenza, non fuori campione; per questo c'è H1.

**Esito §25 (3 novembre 2026): v1.16 non adottata, lo storico lungo resta fuori dai prezzi.** K1 superato (R1 0 voci in tutti e quattro i casi). K2 **no**: con lo storico E2r 2 voci contro 1 della v1.15 (in più base1-8 PSA 10, stimato 3.047 $ contro 8.000 $ delle vendite recenti). K3 sì nei numeri: con lo storico errore 6,69% contro 6,89% di tcgcharts, R4 80,3% (la v1.15 con lo storico: 6,76%, R4 86,6%). K4 **no**: senza storico R4 85,3% (soglia 85%), errore 7,40% contro 7,38%. K5 **no**: N1 RC +4,5% e N5 scenario sfavorevole +3,0% (soglia 2%). K6 sì: dopo il 1° settembre copertura 76,4% (v1.15: 86,6%). La direzione è giusta per lo storico (forchetta di nuovo all'80%) ma il fattore peggiora il resto: sui 90 giorni allarga la forchetta e nel mercato simulato reagisce troppo ai crolli.

**Esito §26 (3 novembre 2026): non superato, il paniere resta per carta e voto.** Sui 5 semi (25 ere): con una carta un voto P1 0,97 (sì) ma P2 0,765 (soglia 0,80) e 0,042 sotto la v1.4 (0,807; soglia 0,03). Tenere un solo voto per carta butta via vendite vere: l'indice segue il mercato peggio. La pagina dell'indice raggruppa comunque le righe per carta.

**Esito §27 (3 novembre 2026): non superato, la storia ricostruita non si mostra.** H1 sì (5 semi, 25 ere, settimane 38–63: quota 0,945, correlazione 0,747). H2 sì (476 coppie di rivendite dello stesso cert su 25 carte: pendenza 0,99, intervallo al 95% 0,74–1,16). H3 sì (errore quadratico −29,6%). H4 **no**: dalla base a oggi le variazioni a 4 settimane dell'indice ricostruito e di quello pubblicato hanno correlazione mediana 0,66 (Mega Evoluzione 0,81, Scarlatto e Violetto 0,70, generale 0,69, Spada e Scudo 0,63, Wizards of the Coast 0,25, Base Set 0,00; soglia 0,80). Con lo storico il motore racconta un'altra storia recente, soprattutto nel vintage: è lo stesso nodo di D128 (lo storico cambia le stime, non solo il passato). Gli indici ricostruiti seguono bene le rivendite vere prima della base, ma attaccarli a quelli pubblicati non è coerente. Risultati in `results/index_history/summary.json` e `results/index_history_H1.json`.

## 28. Indice: paniere a strati per voto (registrato il 3 novembre 2026, prima del codice; D143)

**Problema (Oscar).** Il paniere prende le 10 combinazioni carta e voto più vendute: nel vintage restano solo PSA 7 e 8 (Wizards of the Coast e Base Set: nessun PSA 9 o 10), nel moderno solo PSA 10. L'indice racconta un solo strato di mercato.

**Modifica (`strata` = 2).** Al ribilanciamento, prima si riservano fino a 2 posti per ognuno dei voti 10, 9, 8 e 7 alle combinazioni di quel voto con almeno 4 vendite credibili nelle 13 settimane (le più vendute); poi i posti rimasti (fino a 10) alle più vendute in assoluto con la regola attuale (almeno 6). Pesi uguali, concatenamento e base comune come prima.

| # | Criterio (§7, 5 semi del mercato simulato, parametri della v1.2) | Soglia |
|---|---|---|
| S1 | Quota dei movimenti veri a 12 settimane catturata, mediana tra ere e semi | tra 0,80 e 1,20 |
| S2 | Correlazione con i movimenti veri, mediana tra ere e semi | ≥ 0,80, e non più di 0,03 sotto la v1.4 sugli stessi semi |
| S3 | (solo riportato) sui dati veri: quante voci per voto nei panieri di oggi | — |

Se S1 e S2 passano, il sito usa il paniere a strati.

**Esito §28 (3 novembre 2026): non superato, il paniere resta quello della v1.4.** Sui 5 semi (25 ere): con i posti riservati per voto S1 1,03 (sì) ma S2 0,760 (soglia 0,80) e 0,046 sotto la v1.4 (0,807; soglia 0,03). I voti alti con poche vendite rendono l'indice più rumoroso: segue peggio il mercato vero. Risultati in `results/index_seedN_strata.json` e `results/index_strata_summary.json`.

## 29. Indici calcolati interamente con lo storico lungo (registrato il 3 novembre 2026, prima del codice; D148)

**Idea (diversa da §27).** I prezzi delle carte restano sui dati di oggi (D128). Gli indici invece si calcolano **per intero** con motore e indici (v1.4, gruppi D136 e D142) sulle vendite con lo storico lungo (`SLABWISE_TC_HISTORY=1`), dal primo paniere abbastanza pieno a oggi: nessun incastro con l'indice di oggi (il problema di H4 in §27). Base comune come in D121, sulla serie con lo storico.

**Paniere minimo (regola).** Come §27: una serie parte dalla prima revisione con almeno 5 voci (era, set, Giappone) o 15 (generale).

| # | Criterio | Soglia |
|---|---|---|
| J1 | Mercato simulato: l'algoritmo è quello del §7 (superato: quota 1,02, correlazione 0,807) e del §27 H1 sui dati scarsi (superato: 0,945 e 0,747) | già superato, si riporta |
| J2 | Vendite vere ripetute dello stesso cert (archivio delle case d'asta), coppie consecutive nello stesso voto, **in tutto il periodo** coperto dall'indice d'era della carta: retta Δlog prezzo su Δlog indice | pendenza tra 0,70 e 1,30, intervallo al 95% (bootstrap per carta) sopra 0,30 |
| J3 | Stesse coppie: errore quadratico di Δlog prezzo corretto con l'indice contro senza | almeno il 10% in meno |
| J4 | Coppie con la prima vendita dopo la base dell'indice pubblicato oggi (almeno 30 coppie, altrimenti non superato): errore quadratico corretto con l'indice storico contro quello pubblicato | non più del 5% sopra |

Se J1–J4 passano, il sito prende gli indici (generale, ere, set, Giappone) dal calcolo con lo storico e lo dice nella pagina dell'indice; i prezzi delle carte non cambiano. Se no, gli indici restano quelli di oggi e si dice quale criterio non passa.

**Esito §29 (3 novembre 2026): superato, gli indici del sito si calcolano con lo storico lungo.** J1 sì (riportato). J2 sì: 717 coppie di rivendite dello stesso cert su 29 carte, pendenza 1,21, intervallo al 95% 1,02–1,35. J3 sì: errore quadratico −41,4%. J4 sì: 117 coppie dopo la base dell'indice pubblicato, errore con l'indice storico 0,98 volte quello con l'indice pubblicato. Indici con storia: Wizards of the Coast, EX, Spada e Scudo, Sole e Luna, XY dal 6 gennaio 2023; Nero e Bianco dall'aprile 2023; Scarlatto e Violetto e Giappone dall'ottobre 2023; Mega Evoluzione dal gennaio 2026. Risultati in `results/index_full_history/summary.json`.

## 30. v1.17: salti di prezzo riconosciuti quando più vendite recenti concordano (registrato il 4 novembre 2026, prima del codice; D155)

**Problema (diagnosi del 4 novembre sulle 23 carte fermate dal controllo d'ingresso).** Non è la scala dei voti: per quasi tutte il gradino 10→9 atteso coincide con quello stimato dalle vendite. In ottobre molte carte dell'era di mezzo e della classica hanno cambiato prezzo di 2–5 volte in poche settimane, con vendite coerenti tra loro (Gyarados Call of Legends PSA 9 da 600–800 $ a 3.200–4.600 $; Gengar Legend Maker PSA 9 da circa 1.100 $ a 3.000–4.200 $; Giratina LV.X DP38 PSA 9 da 2.000–4.200 $ a 19.000–35.000 $). La deriva del livello è lenta (`q_L`), quindi le vendite nuove ricevono credibilità bassa e la stima resta indietro: E2r le ferma (giusto) e il motore pubblicherebbe prezzi 2–3 volte sotto il mercato.

**Modifica (v1.17, `jump` = vero).** A ogni nuovo calcolo di una carta, le sue vendite delle ultime 4 settimane si confrontano con la previsione della stima precedente (stesso voto, stessa sede, stessa lingua, fattore d'era applicato). Se sono almeno 3, la mediana degli scarti in log è oltre ±0,35 (×1,42) e almeno il 75% degli scarti ha lo stesso segno e almeno metà di quella mediana, si registra un **salto** per la carta: alla data della prima di quelle vendite, con varianza J = mediana². Il salto resta registrato. Nel modello (GLS esatto della passeggiata casuale) le vendite precedenti il salto ricevono J in più nella varianza e nella parte condivisa tra loro: restano informative sulla scala dei voti (le differenze tra voti), ma non tengono più fermo il livello di oggi. Parametri fissati qui: 4 settimane, 3 vendite, 0,35, 75%.

| # | Criterio (regole del §18) | Soglia |
|---|---|---|
| T1 | R1 su `sales_all` di oggi (catalogo) | 0 voci |
| T2 | E2r sullo stesso insieme | non più voci della v1.15 |
| T3 | Fase R su `sales_tc`: v1.17 meno v1.15 | estremo superiore dell'intervallo al 95% ≤ +0,2 punti |
| T4 | Copertura R4 su `sales_tc` | tra 75% e 85% |
| T5 | Mercato simulato: le 23 prove del §5 contro la v1.15 | N1–N6 |
| T6 | Prova prospettica: T1, T3 e T4 sulle vendite dopo il 4 novembre, appena sono almeno 2.000 | come sopra |

Solo riportato: quante delle 23 carte fermate il 4 novembre passano il controllo d'ingresso con la v1.17. Se T1–T5 passano, la v1.17 si adotta e T6 diventa obbligatoria come S6 per la v1.15. Se no, la v1.15 resta e le carte in forte rialzo aspettano.

**Esito §30 (4 novembre 2026): T2 non superato, la v1.17 non si adotta.** T1 sì: R1 0 voci su 908 con entrambe le versioni (`sales_all` ricostruito oggi). **T2 no**: E2r 3 voci con la v1.17 contro 1 con la v1.15 (in più dp5-98 PSA 9, stima 22.055 $ contro 12.100 $ delle vendite recenti; hgss3-10 PSA 10, 110.225 $ contro 50.400 $): su due carte del catalogo il salto porta la stima oltre il mercato. T3 sì: fase R su `sales_tc` (15.471 vendite) v1.17 meno v1.15 −0,01 punti [−0,04; +0,04]. T4 sì: copertura R4 80,4%. T5 interrotto dopo 12 lavori su 23 (inutile dopo T2). Solo riportato: delle 23 carte fermate il 4 novembre, con la v1.17 ne passano 5 invece di 2 (in più dp2-17, ex12-5, ex4-94). Diagnosi del poco effetto: i salti vengono riconosciuti (es. col1-SL10 alla settimana 191, J = 0,27), ma in molte carte è salito soprattutto il PSA 9 rispetto agli altri voti (Rayquaza Call of Legends: PSA 9 da circa 3 a circa 8 volte il PSA 8), e il salto di livello non cambia la scala dei voti. Il codice resta, spento (`jump=False`); un nuovo tentativo si registra solo con un'idea nuova.

## 31. Quante voci nel paniere: 10, 15 o 20 per era, 30 o 60 per il generale (registrato il 4 novembre 2026, prima del codice; D167)

**Domanda (Oscar).** "Non è un po' riduttivo contare solo 10 carte per indice? Cosa succederebbe raddoppiandole?" Il 4 novembre ogni era ha almeno 28 combinazioni carta e voto con 6 o più vendite in 13 settimane (Vintage 171, Contemporanea 157, Classica 140, Moderna 92, Di mezzo 73, Giappone 28); la 20ª voce ne ha almeno 20.

**Varianti.** Stesso algoritmo (§29: peso uguale, concatenato, ribilanciamento ogni 13 settimane, almeno 6 vendite credibili, tutto lo storico); cambia solo il numero massimo di voci: K = 10 (oggi), 15, 20 per gli indici d'era e Giappone; 30 (oggi) e 60 per il generale. Indici di set invariati (10).

**Misure** (coppie di rivendite dello stesso cert, stesso voto, come J2–J3 del §29; per il generale tutte le coppie inglesi contro l'indice generale):
- Q1: riduzione dell'errore quadratico sulle coppie (J3);
- Q2: pendenza (J2) e intervallo al 95% per carta;
- Q3: rumore: mediana di |variazione settimanale in log| dell'indice, media sulle ere.

| # | Criterio, per una variante contro l'attuale (10 o 30) | Soglia |
|---|---|---|
| Q1 | riduzione dell'errore | non più bassa di quella attuale meno 0,01 |
| Q2 | pendenza | tra 0,70 e 1,30, estremo inferiore dell'intervallo oltre 0,30 |
| Q3 | rumore | non oltre quello attuale più 10% |

Si adotta la K più grande che passa Q1–Q3 (prima 20, poi 15; per il generale 60). Se nessuna passa, resta 10 (30). Lo script è `scripts/index_k_test.py`, che gira sul workflow `prova-indici.yml`; risultati in `results/index_k/summary.json`.

**Esito §31 (5 novembre 2026): superata, si adottano 20 voci per era e 60 per il generale.** Su 717 coppie di rivendite (indici d'era): riduzione dell'errore Q1 0.332 con 10 voci, 0.333 con 15, 0.370 con 20; pendenza Q2 1.27, 1.25, 1.29 (intervallo con 20: 1.07–1.51); rumore Q3 0.0180, 0.0176, 0.0178. Generale, 630 coppie: Q1 0.344 con 30 voci, 0.366 con 60; pendenza 1.01 e 1.03; rumore 0.0143 e 0.0121. Passano K15, K20 e G60; per la regola si prende la più grande.

**Esito L8 della v1.14 (5 novembre 2026): non superata.** Vendite pulite dopo il 30 ottobre: 2.021 (2.020 valutate in fase R, stimatori addestrati sui dati precedenti). L1 **no**: R1 5 voci su 1.003 (base1-8, col1-15, dc1-6, hgssp-HGSS03, neo1-9/1st, tutte PSA 10). L4 sì: v1.14 meno v1.10 −0,20 punti [−0,42; −0,02]. L5 **no**: copertura 66,7% (v1.10: 65,6%). Confronto riportato, sugli stessi dati: la v1.10 ha R1 85 voci su 1.003; la v1.15, che il sito usa dal 2 novembre, R1 0 voci su 1.058, fase R −0,80 punti [−1,26; −0,42] contro la v1.10, copertura 68,1%. La regola di D103 ("se L8 non passa, il sito torna alla v1.10") era scritta quando la v1.14 era il motore del sito; oggi tornare alla v1.10 peggiorerebbe molto i prezzi (85 voci R1 contro 0). Il ritorno è sospeso e la scelta passa a Oscar (D171). La copertura sotto il 75% riguarda tutte le versioni: nel rialzo di ottobre le forchette sono troppo strette; la prova S6 della v1.15 (vendite dopo il 2 novembre, oggi 630) lo misurerà di nuovo.

## 32. Due bande: il valore (blu) e il mercato (rosa) (registrato il 6 novembre 2026, prima del codice; D173)

**Domanda (Oscar).** Forchette troppo larghe renderebbero i grafici poco leggibili; meglio tenere il fair value nella sua banda e "avvertire con una seconda forchetta dell'alta volatilità in corso". Dopo il 30 ottobre la copertura delle vendite è 66–68% (D171–D172).

**Modifica.** La banda **blu** resta quella di oggi (valore stimato ± incertezza della stima, 80%). Nuova banda **rosa**: dove cadono le vendite. Per ogni vendita, scarto standardizzato z = (log prezzo − stima della settimana prima con lo scarto di sede) / s, con s² = sd² + (σ² della sede + σ_q²)·κ (la banda del controllo R4). Per ogni era (e Giappone): v_e(t) = media esponenziale di z² con emivita 4 settimane fino alla settimana precedente; v0_e(t) = media di z² di tutta la storia dell'era fino alla settimana precedente; fattore f_e(t) = √max(1, v_e/v0_e). Correzione automatica della copertura (adaptive conformal inference): moltiplicatore c, all'inizio 1, ogni settimana c ← c·exp(0,5·(quota di vendite fuori dalla rosa la settimana prima − 0,20)), tra 0,8 e 3. Rosa = stima ± 1,2816·s·f_e·c. **Avviso "mercato agitato"** quando f_e ≥ 1,5. Parametri fissati qui: emivita 4, γ 0,5, limiti 0,8–3, soglia 1,5.

| # | Criterio (vendite di `sales_all` con tcgcharts del 5 novembre, fase R) | Soglia |
|---|---|---|
| V1 | copertura della rosa sulle vendite dopo il 30 ottobre | tra 75% e 85% |
| V2 | copertura della rosa su tutto il periodo | tra 75% e 85% |
| V3 | per ogni era, copertura su tutto il periodo | tra 70% e 90% |
| V4 | mercati calmi (settimane ed ere con f_e ≤ 1,1): mediana di f_e·c | non oltre 1,10 |

Solo riportato: quota di settimane ed ere con avviso, copertura della banda di oggi. Se V1–V4 passano, la rosa e l'avviso vanno sul sito (grafici e schede) e la promessa dell'80% si riferisce alla rosa; la blu resta il fair value. Script `scripts/band_test.py` sulle righe della fase R (`PHASE_R_ROWS`).

**Esito §32 (6 novembre 2026): non superata, la rosa così non si adotta.** Fase R della v1.15 su 56.191 vendite. V1 sì: copertura dopo il 30 ottobre 77.6% (oggi 68.9%). **V2 no**: 73.9% su tutto il periodo (oggi 74.5%). **V3 no**: Classica 51%, Contemporanea 81%, Di mezzo 42%, Giappone 65%, Moderna 62%, Vintage 68%. V4 sì: 0.96. Avvisi: 0% delle settimane ed ere. Diagnosi: il fattore di volatilità quasi non scatta (la media di lungo periodo comprende già i periodi agitati), e il moltiplicatore unico c segue la Contemporanea, che ha metà delle vendite; le ere con meno vendite (Classica, Di mezzo) restano scoperte tutto il tempo, non solo a ottobre. Il problema principale non è la volatilità del momento ma una banda tarata male per era.

## 33. Banda rosa tarata per era (registrato il 6 novembre 2026, dopo l'esito del §32 e prima di questa prova; D175)

**Trasparenza.** Questa variante nasce dalla diagnosi del §32, quindi dopo aver visto quei dati: per questo, oltre a V1–V4 sugli stessi dati, serve una prova sul futuro (V5) prima di considerarla confermata.

**Modifica rispetto al §32.** Tutto uguale (z, f_e, emivita 4, avviso a 1,5), ma il moltiplicatore della correzione automatica è **uno per era** (c_e, Giappone compreso), aggiornato solo con le vendite di quell'era: c_e ← c_e·exp(0,5·(quota fuori la settimana prima − 0,20)), tra 0,8 e 3.

| # | Criterio | Soglia |
|---|---|---|
| V1–V4 | come §32, sugli stessi dati | come §32 |
| V5 | V1 e V3 sulle vendite dopo il 6 novembre, appena sono almeno 2.000 | come sopra |

Se V1–V4 passano, la rosa e l'avviso vanno sul sito subito, con la nota che la prova sul futuro è in corso; se V5 non passa, si tolgono.

**Esito §33 (6 novembre 2026): non superata.** V1 sì (78.2%), V2 sì (75.1%), **V3 no** (Classica 66%, Contemporanea 78%, Di mezzo 61%, Giappone 73%, Moderna 70%, Vintage 74%), V4 sì (0.94). Moltiplicatori finali per era: Classica 2.21, Contemporanea 0.97, Di mezzo 2.93, Giappone 1.47, Moderna 1.68, Vintage 1.40; quello della Di mezzo arriva quasi al limite di 3. Lettura: la banda di partenza è troppo stretta proprio nelle ere con meno vendite, in modo stabile; una correzione a valle insegue il problema senza risolverlo. La causa sta nel motore: il rumore delle singole vendite (σ della sede) è stimato uguale per tutte le ere. Non si fanno altri ritocchi a questa famiglia di prove; il prossimo passo è un rumore delle vendite per era nel motore, da registrare come nuova versione.

## 34. v1.18: rumore delle vendite per era (registrato il 6 novembre 2026, prima del codice; D177)

**Problema (§32–§33, D176).** Le forchette coprono bene la Contemporanea (78–81%) e male le ere con meno vendite (Classica 51–66%, Di mezzo 42–61%), in modo stabile nel tempo. Il motore usa un solo rumore delle vendite (σ di eBay e delle aste, per un fattore κ unico) per tutte le carte.

**Modifica (v1.18, `era_noise` = vero).** Un fattore di rumore per ogni era del motore, κ_e, all'inizio 1. Ogni settimana, per ogni era con almeno 10 vendite credibili (probabilità di essere buone > 0,8): rapporto ρ_e = mediana(r²/var)/0,455 (come la v1.12, ma per era); κ_e ← κ_e·ρ_e^λ con λ = 1 − 0,5^(1/26) (emivita 26 settimane), tra 0,25 e 4. La varianza del rumore di ogni vendita (e della copia singola) è moltiplicata per κ·κ_e della sua era. La banda R4 usa lo stesso fattore. Parametri fissati qui: 10 vendite, emivita 26, limiti 0,25–4.

| # | Criterio (regole del §18) | Soglia |
|---|---|---|
| W1 | R1 su `sales_all` con tcgcharts del 5 novembre | 0 voci |
| W2 | E2r sullo stesso insieme | non più voci della v1.15 (3) |
| W3 | Fase R sullo stesso insieme: v1.18 meno v1.15 | estremo superiore dell'intervallo al 95% ≤ +0,2 punti |
| W4 | Copertura R4 sullo stesso insieme | tra 75% e 85% |
| W5 | Copertura R4 per era del sito (Vintage, Classica, Di mezzo, Moderna, Contemporanea, Giappone) | ognuna tra 70% e 90% |
| W6 | Mercato simulato: le 23 prove del §5 contro la v1.15 | N1–N6 |
| W7 | Prova prospettica: W1, W3, W4, W5 sulle vendite dopo il 6 novembre, appena sono almeno 2.000 | come sopra |

Se W1–W6 passano, la v1.18 si adotta e W7 diventa obbligatoria. Il mercato simulato gira sul workflow `prova-motore.yml`.

**Esito §34 (6 novembre 2026): non superata, la v1.18 non si adotta.** W1 sì (R1 0 voci su 1.058). W2 sì (E2r 1 voce, la v1.15 ne ha 3). W3 sì: v1.18 meno v1.15 −0,02 punti [−0,06; +0,01] su 56.191 vendite. **W4 no**: copertura 74,4% (dopo il 30 ottobre 69,7%). **W5 no**: Classica 58,5%, Di mezzo 47,2%, Moderna 60,0%, Giappone 62,4% (Vintage 77,1%, Contemporanea 79,7%); con la v1.15: 50,4%, 41,9%, 61,6%, 65,4%, 69,3%, 81,9%. W6 interrotta (inutile dopo W4–W5). Lettura: il rumore per era migliora la Classica, la Di mezzo e il Vintage di 6–8 punti ma non basta; le ere del motore (wotc, ex_dp, bw_xy, sm_swsh, sv) non coincidono con quelle del sito, e nelle ere scoperte gli scarti sono soprattutto da una parte (il motore in ritardo, D172), che un rumore più grande non corregge. Codice spento (`era_noise=False`).

## 35. Lo storico lungo nei prezzi, con il motore v1.15 (registrato il 6 novembre 2026, prima della prova; D188)

**Problema.** Su 289 carte, 64 voti non mostrano un valore (nessuna vendita propria nei dati dei prezzi, o stima in revisione), tra cui 22 PSA 10, e 46 PSA 10 sono "Stimato". Molte di queste carte passano di mano poche volte l'anno: nei prezzi entrano solo i 90 giorni di tcgcharts più le aste (D77, D121), mentre lo storico lungo (dal 2017, D80, D123) serve agli indici e all'ultima vendita nota. Lo storico è stato provato solo con la v1.10 (D83–D86: H3 mancato di 0,02 punti, H4 copertura 87,9%); da allora il motore è la v1.15 (forchetta tarata sulla copertura, D110, D124).

**Modifica.** Nei prezzi entrano anche le vendite dello storico tcgcharts dal 1° luglio 2022 (D85), con le stesse regole delle altre vendite tcgcharts (titolo riconosciuto dal nostro abbinamento, doppioni per id, pagamenti in attesa fuori). Motore invariato (v1.15, parametri adottati).

| # | Criterio | Soglia |
|---|---|---|
| X1 | R1 sulle vendite con lo storico | 0 voci |
| X2 | E2r sulle stesse | al massimo 3 voci (come la v1.15 oggi) |
| X3 | Fase R sulle vendite valutate in entrambe le corse (stesso id): errore medio \|log\| con lo scarto di sede, con storico meno senza | estremo superiore dell'intervallo al 95% (bootstrap per carta) ≤ +0,2 punti |
| X4 | Copertura della forchetta all'80% sulle stesse vendite | con storico ≥ senza − 1 punto, e ≤ 85% |
| X5 | Build del sito con e senza storico | meno voti senza valore e meno PSA 10 "Stimato" |
| X6 | Voti con almeno 5 vendite in 90 giorni e valore a più di 0,5 in log dalla loro mediana | non più che senza storico |
| X7 | Prova prospettica: X1, X3, X4 sulle vendite dopo il 6 novembre, appena sono almeno 2.000 | come sopra |

Se X1–X6 passano, il sito usa lo storico nei prezzi e X7 diventa obbligatoria. Script `scripts/history_test.py`, workflow `prova-storico.yml`; risultati in `results/history/summary.json`.

**Esito §35 (6 novembre 2026): non superata, lo storico lungo resta fuori dai prezzi.** X1 sì (R1 0 voci). **X2 no**: E2r 4 voci (soglia 3). X3 sì: con lo storico l'errore scende di 0,37 punti [−0,52; −0,24] su 57.267 vendite valutate in entrambe le corse (13,63% → 13,27%). X4 sì: copertura della forchetta all'80% dal 74,2% all'83,6%. **X5 no**: i voti senza valore scendono da 64 a 45, ma i PSA 10 "Stimato" salgono da 46 a 53. X6 sì (8 voci lontane dalla mediana recente, come senza storico). Risultati in `results/history/summary.json`.

## 36. Storico lungo nei prezzi con revisione sulle vendite recenti, con e senza deriva per carta (registrato il 6 novembre 2026, prima del codice; D204)

**Problema (dopo il §35, D193).** Con lo storico lungo nei prezzi i voti "in revisione" salgono da 22 a 32 e E2r ha 4 voci. Due cause diverse: (1) carte salite di 2–4 volte in poche settimane, dove la stima segue le vendite di oggi ma la regola D98 la confronta con la mediana di 13 settimane, che resta indietro; (2) carte con poche vendite, dove il cammino casuale comune a tutte le carte (`q_L` tarato su tutte) tiene il livello vicino ai prezzi vecchi.

**Modifiche.**
- **Braccio A**: storico tcgcharts dal 1° luglio 2022 nei prezzi (come il §35) e regola di revisione D98 con il riferimento recente di E2r (§23): mediana delle vendite del voto negli ultimi 30 giorni se sono almeno 5, altrimenti delle ultime 5 vendite delle 13 settimane (tutte, se sono meno di 5). Soglia invariata: più di 2 volte. Motore v1.15.
- **Braccio B**: A più la deriva propria per carta (`card_drift` = vero, D29: `q_c = q_L · κ_c`, κ dagli errori di previsione della carta, priore di 52 settimane, limiti 0,5–8; codice invariato).
- **Riferimento**: il sito di oggi, senza storico, v1.15, D98 a 13 settimane.

| # | Criterio (ogni braccio contro il riferimento) | Soglia |
|---|---|---|
| Y1 | R1 sulle vendite con lo storico | 0 voci |
| Y2 | E2r sulle stesse | al massimo 3 voci |
| Y3 | Fase R sulle vendite valutate in entrambe le corse (stesso id): errore medio \|log\| con lo scarto di sede, braccio meno riferimento | estremo superiore dell'intervallo al 95% (bootstrap per carta) ≤ +0,2 punti |
| Y4 | Copertura della forchetta all'80% sulle stesse vendite | ≥ riferimento − 1 punto, e ≤ 85% |
| Y5 | Build del sito: voti senza valore (nessuna vendita o in revisione) + PSA 10 "Stimato" | meno del riferimento |
| Y6 | Voti con almeno 5 vendite in 90 giorni e valore a più di 0,5 in log dalla loro mediana | non più del riferimento |
| Y7 | Prova prospettica: Y1–Y4 sulle vendite dopo il 6 novembre, appena sono almeno 2.000 | come sopra |

Se passano entrambi, si adotta quello con l'errore Y3 più basso; se ne passa uno, quello; se nessuno, il sito resta com'è. Il braccio adottato rende Y7 obbligatoria (il criterio Y5 è stato pensato dopo aver visto i dati del §35). Solo riportati: voti in revisione, voti senza vendite, PSA 10 "Stimato" separatamente. Script `scripts/forget_test.py`, workflow `prova-dimenticare.yml`; risultati in `results/forget/summary.json`.

**Esito (6 novembre 2026, D205).** Nessun braccio adottato. A: Y1 0 voci; Y2 **4 voci** (soglia 3) → non passa; Y3 −0,28 punti [−0,39; −0,18]; Y4 73,9% → 83,4%; Y5 111 → 83; Y6 33 → 3. B: Y1 1 voce, Y2 12 voci, Y5 130 → non passa. Y7 non si applica.

## 37. Salti di un singolo voto (registrato il 6 novembre 2026, prima di eseguirla; D206)

**Problema.** Nel braccio A del §36, 3 delle 4 voci E2r sono voti saliti di 2–3 volte in poche settimane (Snorlax Jungle 1st PSA 9, Kyogre EX Double Crisis PSA 9, Lugia Aquapolis PSA 10). Il salto per carta (§30) non basta quando sale un solo voto.

**Modifica (braccio C, `grade_jump` = vero).** Braccio A del §36 (storico nei prezzi, revisione sulle vendite recenti, motore v1.15) più: a ogni nuovo calcolo di una carta, per ogni voto, le vendite di quel voto delle ultime 4 settimane (dopo l'ultimo salto dello stesso voto) si confrontano con la previsione della stima precedente; se sono almeno 3, la mediana degli scarti in log è oltre ±0,35 e almeno il 75% ha lo stesso segno e almeno metà di quella mediana, si registra un salto del voto alla data della prima di quelle vendite, con varianza J = mediana². Le vendite **di quel voto** precedenti il salto ricevono J in più nella varianza e nella parte condivisa tra loro; le vendite degli altri voti no. Soglie di D155, non ritoccate. Il salto per carta resta spento.

**Criteri.** Y1–Y6 del §36, identici, braccio C contro lo stesso riferimento (sito di oggi). Si adotta C solo se li passa tutti; poi Y7 (prospettica, dopo almeno 2.000 vendite nuove) è obbligatoria. Il braccio A si riesegue solo come confronto e non si può adottare. Script `scripts/grade_jump_test.py`, workflow `prova-salti-voto.yml`; risultati in `results/gradejump/summary.json`.

**Esito (6 novembre 2026, D210).** Braccio C adottato come v1.20. C: Y1 0 voci; Y2 0 voci; Y3 −0,28 punti [−0,40; −0,18]; Y4 73,9% → 83,5%; Y5 111 → 82; Y6 33 → 0. A (solo confronto): come nel §36, Y2 4 voci. Y7 (prospettica) da eseguire appena ci sono almeno 2.000 vendite dopo il 6 novembre. *14 novembre 2026: Y7 rinviata, circa 1.200 vendite di tcgcharts dopo il 6 novembre (prima della pulizia), perché la raccolta giornaliera è stata ferma dal 5 al 14 novembre (D297); nuovo controllo il 18 novembre.* Da D241 (9 novembre 2026, prima di Y7): se Y7 non passa la v1.20 resta e si corregge con una nuova prova registrata, senza ritorno alla v1.15.

## 38. Titoli giapponesi: sigla e nome giapponese del set, trattini e apostrofi (registrato il 7 novembre 2026, prima del codice; D214)

**Domanda.** Le tre regole nuove del riconoscitore dei titoli giapponesi (D214) fanno riconoscere più vendite della carta giusta senza attribuire vendite alla carta sbagliata?

**Modifica.** Nel riconoscitore (`slabwise/sources/auction_titles.py`, voci del catalogo giapponese): (1) il set vale anche se il titolo contiene la sigla del nostro codice (`ja:m3-086` → "m3", `ja:sv11b-169` → "sv11b", `ja:sv-p-288` → "sv-p"), come parola intera; le sigle dei set con nome (vintage) non si usano; (2) il set vale anche se il titolo contiene il nome giapponese del set della nostra scheda; (3) nel titolo un trattino prima di gx, ex, v, vmax, vstar vale uno spazio e gli apostrofi si ignorano, anche nel nome della carta. Numero e nome restano obbligatori come oggi.

**Criteri** (tutti, altrimenti non si adotta).
- **T1, nessuna carta sbagliata**: su tutti i titoli giapponesi delle vendite del sito (`sales_all` costruito come nel build) e sui titoli delle 10 carte della diagnosi, 0 titoli che passano da una carta del catalogo a un'altra; i titoli "ambigui" non aumentano.
- **T2, lettura a mano**: leggo tutti i titoli distinti riconosciuti in più sulle 10 carte della diagnosi; se anche uno solo descrive un'altra carta (altra stampa, altro numero, altra lingua, lotto), non si adotta.
- **T3, prezzi delle giapponesi già sul sito**: con le vendite riconosciute in più, il controllo del motore del sito (`real_r1.py --adopted --v120`, D213) non dà voci R1 o E2r nuove sulle giapponesi.

Le carte con l'abbinamento sbagliato (D214 a) escono dalla coda in ogni caso: non dipende da questa prova.

**Esito (7 novembre 2026, D214).** Adottate. T1: su 14.252 titoli giapponesi distinti (vendite tcgcharts e storico, più le 10 carte della diagnosi, con 105 stampe nel riconoscitore) 0 titoli passano da una carta a un'altra, ambigui 1 → 1, nessun titolo perso; 462 titoli riconosciuti in più, uno solo su una carta diversa da quella di tcgcharts (un "SV2a Japanese #168 Charmander" che tcgcharts ha messo sulla Charmander inglese: il titolo è giapponese, il nostro riconoscimento è giusto e nel build quella vendita resta fuori). T2: letti tutti i titoli distinti in più delle 10 carte (Clefairy M3, Victini SV-P, Zekrom SV11B, Mewtwo GX Shining Legends, Kyogre EX Double Crisis): tutti della carta giusta; letto anche un campione dei titoli in più delle giapponesi già sul sito, tutti giusti. T3: vendite giapponesi del sito 43.620 → 44.765; `real_r1.py --adopted --v120` R1 0 e E2r 0 sia prima sia dopo.

## 39. Titoli inglesi: trattini, tag team a tre, sottoinsiemi, promo senza prefisso (registrato il 7 novembre 2026, prima del codice; D216)

**Domanda.** Le quattro regole nuove del riconoscitore inglese (D216) fanno riconoscere più vendite della carta giusta senza attribuire vendite alla carta sbagliata?

**Modifica.** In `slabwise/sources/auction_titles.py` (titoli inglesi) e `scripts/card_requests.py` (nomi delle candidate): le regole (1)–(5) di D216 (la (5), anno d'inizio della serie per i Black Star Promo, aggiunta il 7 novembre prima di lanciare la prova), accese da `SLABWISE_EN_RULES` ("1", default; "0" per la prova). Nome, set e numero restano obbligatori come oggi; gli anni anche.

**Criteri** (tutti, altrimenti non si adotta).
- **T1, nessuna carta sbagliata**: su tutti i titoli inglesi delle vendite tcgcharts e dello storico, con nel riconoscitore tutte le carte del catalogo più le 14 candidate della diagnosi, 0 titoli che passano da una carta a un'altra; i titoli "ambigui" non aumentano.
- **T2, lettura a mano**: leggo un campione di 10 titoli distinti riconosciuti in più per ognuna delle 14 candidate (tutti, se sono meno di 10) e un campione di 40 titoli riconosciuti in più sulle carte del catalogo; se anche uno solo descrive un'altra carta (altro numero, altra stampa, altra lingua, lotto), non si adotta.
- **T3, prezzi del sito**: con le vendite riconosciute in più, `real_r1.py --adopted --v120` non dà voci R1 o E2r nuove.

**Esito (7 novembre 2026, D216).** Non adottate: passano T1 e T2, non T3. T1: su 126.763 titoli inglesi distinti (vendite tcgcharts e storico, 290 carte nel riconoscitore) 0 cambi di carta, ambigui 72 → 72, nessun titolo perso, 628 riconosciuti in più, nessuno su una carta diversa da quella di tcgcharts. T2: letti 10 titoli in più per ognuna delle 14 candidate (meno dove erano meno) e 40 sulle carte del catalogo: tutti della carta giusta (nota a parte: un titolo "PSA 8 OC", voto con riserva, conta come PSA 8 anche con il riconoscitore di oggi; da trattare per conto suo). T3: vendite del sito 416.673 → 422.338; `real_r1.py --adopted --v120` passa da R1 0 / E2r 0 a **R1 1 / E2r 1, entrambi su dc1-6** (Team Aqua's Kyogre-EX, Double Crisis): le 213 vendite in più sono sue e vere (lo storico 2022-2025, quando il PSA 9 valeva circa 200 $ contro i 10.000-20.000 $ di oggi), e con loro il motore non tiene il valore del PSA 9 vicino alle vendite recenti (169 contro 66 nelle unità del controllo). Le regole restano nel codice spente (`SLABWISE_EN_RULES=0`). Il difetto è del motore davanti a un rialzo di circa 80 volte nello storico lungo: va corretto lì, con una prova sua, prima di riprovare queste regole.

## 40. Salto di un voto sulle sue ultime vendite; scalini con code più larghe (registrato il 7 novembre 2026, prima del codice; D220)

**Domanda.** Un motore che legge il salto di un voto sulle sue ultime vendite (D) e, in più, accetta scalini tra voti più estremi (E) dà prezzi almeno buoni quanto quelli della v1.20, e regge le vendite in più delle regole dei titoli di D216?

**Riferimento.** R = il motore del sito (v1.20: storico lungo, revisione sulle vendite recenti, salto di voto su 4 settimane), sulle vendite di oggi con lo storico, regole D216 spente.

**Bracci.** D = R con il salto di voto cercato sulle ultime vendite del voto (fino a 5, tra le ultime 13 settimane, almeno 3, tutte dopo l'ultimo salto di quel voto; soglie D155: |mediana| > 0,35, accordo 75%). E = D con il prior Student-t sugli scalini a 2 gradi di libertà invece di 4.

**Criteri per braccio** (tutti):
- Y1: R1 = 0.
- Y2: E2r ≤ 3 e non più di R.
- Y3: differenza dell'errore medio |log| sulle vendite valutate in entrambi, estremo alto dell'intervallo al 95% (bootstrap per carta) ≤ +0,2 punti.
- Y4: copertura della banda all'80% ≥ quella di R meno 1 punto, e ≤ 85%.
- Y5: voti nascosti sul sito (senza vendite proprie, in revisione, PSA 10 "Stimato") non più di R.
- Y6: voti con ≥ 5 vendite in 90 giorni e |log valore − log mediana| > 0,5 non più di R.

**Adozione.** Tra i bracci che passano tutto, quello con l'errore Y3 più basso, come v1.21. Prova a valle: con la v1.21 si rifà il T3 del §39 (vendite con `SLABWISE_EN_RULES=1`): **Y8**, R1 = 0 e nessuna voce E2r in più rispetto alla v1.21 senza le regole; se passa, D216 si adotta. Se nessun braccio passa, resta la v1.20 e D216 resta spento. Il controllo a venire Y7 (§37, dal 14 novembre) vale anche per la v1.21.

**Esito §40 (7 novembre 2026, D229): nessun braccio adottato, resta la v1.20 e D216 resta spento.** R: R1 0, E2r 2 voci (col1-4 PSA 10, dp3-15 PSA 7), Y5 109. **D**: Y1 sì; **Y2 no** (E2r 4 voci, in più ecard3-149 PSA 9 e ex7-105 PSA 9); Y3 sì (−0,03 punti [−0,04; −0,02]); **Y4 no** (copertura 87,7%, sopra il tetto dell'85%; R 87,6%); **Y5 no** (110 contro 109); **Y6 no** (4 voci lontani contro 2). **E**: Y1 sì; **Y2 no** (stesse 4 voci); Y3 sì (−0,02 punti [−0,04; −0,01]); **Y4 no** (87,7%); Y5 sì (108); **Y6 no** (4 contro 2). Y8 non eseguito (nessun braccio adottato). Solo riportato: la copertura all'80% della v1.20 sulle vendite di oggi è già 87,6%, sopra il tetto di Y4; la banda del motore risulta larga, da guardare con una prova registrata a parte.

## 41. Titoli delle promo giapponesi e carte solo giapponesi (registrato il 7 novembre 2026, prima del codice; D231)

**Domanda.** La regola nuova sui numeri delle promo giapponesi ("207/XY-P") e sui nomi dei set promo cambia il riconoscimento delle carte già nel catalogo?

**Dati.** Tutti i titoli delle vendite tcgcharts che abbiamo (vendite recenti e storico lungo), con il catalogo giapponese di oggi.

**Criteri** (tutti):
- U1: nessun titolo che oggi va a una carta del catalogo cambia carta con la regola nuova.
- U2: nessun titolo che oggi va a una carta del catalogo diventa "ambiguo" o non riconosciuto.
- U3: i titoli in più riconosciuti per le carte del catalogo sono letti a mano su un campione di 20 (o tutti, se meno): nessuno di un'altra carta.

**Adozione.** Se U1–U3 passano, la regola si accende e le carte solo giapponesi entrano in coda; ognuna passa poi i controlli di sempre (D97: vendite, titoli ≥ 60%, motore R1/E2r sul lotto, D213). Se una cade, la regola resta spenta e le carte solo giapponesi entrano in coda solo con i titoli "#numero" di oggi.

**Esito §41 (7 novembre 2026): superato, la regola si accende.** 24.404 titoli giapponesi (vendite recenti e storico lungo). U1 sì: 0 titoli cambiano carta. U2 sì: 0 titoli persi o ambigui. U3 sì: 42 titoli in più riconosciuti per le carte del catalogo, tutti di Victini 288/SV-P ("288/SV-P" senza "#"); letti a mano i 20 del campione, tutti di quella carta. Risultati in `results/d231/titles.json`.

## 42. "Box" nei titoli giapponesi (registrato l'8 novembre 2026, prima del codice; D232)

**Domanda.** Se "box" non scarta più il titolo quando è "Special/Stamp/Gift/Premium/Collection/Golden Box", cambia la lettura delle carte già nel catalogo?

**Dati e criteri.** Gli stessi del §41 (tutti i titoli giapponesi delle vendite tcgcharts, catalogo di oggi). V1: nessun titolo che oggi va a una carta del catalogo cambia carta; V2: nessuno diventa ambiguo o non riconosciuto; V3: i titoli in più riconosciuti per le carte del catalogo, campione di 20 letto a mano, sono tutti della carta giusta e nessuno è un prodotto sigillato.

**Adozione.** Se V1–V3 passano la regola si accende; altrimenti resta spenta.

**Esito §42 (8 novembre 2026): superato, la regola si accende.** 26.604 titoli giapponesi. V1 sì (0 titoli cambiano carta), V2 sì (0 persi o ambigui), V3 sì: nessun titolo in più per le carte del catalogo (i titoli "Stamp Box", "Special Box", "Gift Box" riguardano promo non ancora nel catalogo). Prova a mano su titoli reali: "S-P PROMO POKEMON STAMP BOX #227 … PSA 10" va a Pikachu 227/S-P, "Special Box Promo Poncho Wearing Pikachu #207 PSA 10" a Poncho 207, "Stamp Box sealed" e "227/S-P Japanese box PSA 10" restano scartati. Risultati in `results/d232/titles.json`.

## 43. Promo giapponesi dal numero di promo (registrato l'8 novembre 2026, prima del codice; D233)

**Domanda.** Se un titolo giapponese con il numero di promo esatto ("207/XY-P") va alla carta anche senza il nome inglese, cambia la lettura delle carte già nel catalogo, e i titoli in più sono della carta giusta?

**Dati e criteri.** Gli stessi del §41 e §42 (tutti i titoli giapponesi delle vendite tcgcharts e dello storico lungo, catalogo di oggi). W1: nessun titolo che oggi va a una carta del catalogo cambia carta; W2: nessuno diventa ambiguo o non riconosciuto; W3: i titoli in più riconosciuti per le carte del catalogo, campione di 20 letto a mano, sono tutti della carta giusta e nessuno è un prodotto sigillato o un'altra carta. In più, per le 4 Poncho rimaste fuori (207, 208, 230, 231) si rimisura l'ammissione con le regole D232 invariate.

**Adozione.** Se W1–W3 passano la regola si accende; altrimenti resta spenta.

**Esito §43 (8 novembre 2026): superato, la regola si accende.** 26.604 titoli giapponesi. W1 sì (0 titoli cambiano carta), W2 sì (0 persi o ambigui), W3 sì: 16 titoli in più, tutti letti a mano e tutti della carta giusta (Rayquaza 232/XY-P "レックウザ", le Eeveelution 063–070/SV-P "シャワーズ", "サンダース", "エーフィ", "リーフィア", "グレイシア", "ニンフィア"). Rimisura delle Poncho con D232 invariato: nessun cambiamento (207: 17 su 30; 208: 20 su 30; 230: 38 su 64; 231: 42 su 73), perché nei loro titoli "ピカチュウ" è il nome di un'altra carta del catalogo (Pikachu) e la regola li tratta come ambigui. Risultati in `results/d233/titles.json` e `results/d233/poncho.json`.

## 44. Il nome di un'altra carta contenuto nel nome della carta (registrato l'8 novembre 2026, prima del codice; D234)

**Domanda.** Nella regola §43, se il nome di un'altra carta trovato nel titolo non conta come conflitto quando è già contenuto nel nome della carta del numero di promo ("Pikachu" in "Poncho-wearing Pikachu"), cambia la lettura delle carte del catalogo, e i titoli in più sono della carta giusta?

**Dati e criteri.** Gli stessi del §43 (W1–W3), confrontando la regola §44 con la §43 accesa. Si rimisurano le 4 Poncho con D232 invariato; il risultato si riporta qualunque sia.

**Adozione.** Se W1–W3 passano la variante si accende; altrimenti resta la §43.

**Esito §44 (8 novembre 2026): superato, la variante si accende.** 26.604 titoli giapponesi. W1 sì (0 titoli cambiano carta), W2 sì (0 persi o ambigui), W3 sì: 37 titoli in più per le carte del catalogo; letti a mano i 20 del campione, tutti della carta giusta (per esempio "ピカチュウ #272/S-P" → Pikachu 272/S-P, "リザードン #143/S-P" → Charizard 143/S-P, "桜アフロのピカチュウ #211/SM-P" → Pikachu afro 211/SM-P, "イーブイ #287/SM-P" → Eevee). Rimisura delle Poncho con D232 invariato: 207 27 su 30, 208 29 su 30, 230 59 su 64, 231 64 su 73: tutte pronte. Risultati in `results/d234/titles.json` e `results/d234/poncho.json`.

## 45. Quattro correzioni dei titoli inglesi (registrato l'8 novembre 2026, prima del codice; D235)

**Domanda.** Con le correzioni D235 ("Mega Evolutions", promo delle Elite Trainer Box, anni delle promo per serie, anno fra parentesi), cambia la lettura delle carte del catalogo, e i titoli in più sono della carta giusta?

**Dati e criteri.** Tutti i titoli inglesi delle vendite tcgcharts (vendite recenti e storico lungo), catalogo di oggi. X1: nessun titolo che oggi va a una carta del catalogo cambia carta; X2: nessuno diventa ambiguo o non riconosciuto; X3: dei titoli in più riconosciuti per le carte del catalogo, campione di 20 letto a mano, tutti della carta giusta, nessun prodotto sigillato, nessuna versione in metallo, nessuna ristampa XY Evolutions. Si riporta anche quanti titoli in più per ciascuna delle quattro correzioni.

**Adozione.** Se X1–X3 passano le correzioni si accendono; altrimenti restano spente.

**Esito §45 (8 novembre 2026): superato, le correzioni si accendono.** 200.629 titoli inglesi. X1 sì (0 titoli cambiano carta), X2 sì (0 persi o ambigui), X3 sì: 1.709 titoli in più (anni delle promo 931, anno fra parentesi 370, Elite Trainer Box 240, Mega Evolutions 168); letti a mano i 20 del campione, tutti della carta giusta (Pikachu SM162 e Mimikyu SM163 "Team Up", Charizard SM226 "Collector Chest", Charizard V SWSH050 "Champion's Path Elite Trainer Box", Latias ex 239 "Surging Sparks (2024)"), nessun sigillato, metallo o ristampa Evolutions. Risultati in `results/d235/titles.json`.

## 46. Numero senza # né / nei titoli inglesi (registrato l'8 novembre 2026, prima del codice; D236)

**Domanda.** Se in un titolo inglese senza numeri con # o / vale anche il numero scritto da solo (esclusi voto, anni, popolazione), cambia la lettura delle carte del catalogo, e i titoli in più sono della carta giusta?

**Dati e criteri.** Gli stessi del §45, con le correzioni D235 accese in tutti e due i casi. Y1: nessun titolo che oggi va a una carta del catalogo cambia carta; Y2: nessuno diventa ambiguo o non riconosciuto; Y3: dei titoli in più, campione di 40 letto a mano (il doppio del solito, perché la regola è più larga), tutti della carta giusta; se anche uno è di un'altra carta o di un'altra stampa, la regola non passa.

**Adozione.** Se Y1–Y3 passano la regola si accende; altrimenti resta spenta.

**Esito §46 (8 novembre 2026): superato, la regola si accende.** 200.629 titoli inglesi. Y1 sì (0 titoli cambiano carta), Y2 sì (0 persi o ambigui), Y3 sì: 12.443 titoli in più; letti a mano i 40 del campione, tutti della carta giusta (per esempio "Team Rocket 4 Dark Charizard Holo", "Evolving Skies 215 Umbreon VMAX", "Pikachu with Grey Felt Hat SVP 085", "Phantasmal Flames 125 Mega Charizard X ex", "Crown Zenith Radiant Charizard 020"). Risultati in `results/d236/titles.json`.

## 47. Nomi giapponesi delle specie nei titoli (registrato l'8 novembre 2026, prima del codice; D237)

**Domanda.** Se nei titoli giapponesi i nomi delle specie in katakana si leggono anche in inglese (dati PokeAPI), cambia la lettura delle carte del catalogo, e i titoli in più sono della carta giusta?

**Dati e criteri.** Gli stessi del §43 (tutti i titoli giapponesi delle vendite tcgcharts e dello storico lungo, catalogo di oggi, regole D233–D234 accese in tutti e due i casi). Z1: nessun titolo che oggi va a una carta del catalogo cambia carta; Z2: nessuno diventa ambiguo o non riconosciuto; Z3: dei titoli in più, campione di 40 letto a mano, tutti della carta giusta; se anche uno è di un'altra carta o di un'altra stampa, la regola non passa.

**Adozione.** Se Z1–Z3 passano la regola si accende; altrimenti resta spenta.

**Esito §47 (8 novembre 2026): non superato, la regola resta spenta.** 27.290 titoli giapponesi. Z1 sì (0 titoli cambiano carta), Z2 no: 44 titoli oggi letti non si leggono più, perché lo spazio aggiunto attorno al nome spezza i nomi giapponesi scritti a mano nel catalogo ("ひかるルギア" diventa "ひかる ルギア lugia"; così anche "カツラのウインディ", "ひかるレックウザ"); Z3 non serve: solo 6 titoli in più (Umbreon 067/SV-P "ブラッキー", Jolteon Jungle "サンダース"). Risultati in `results/d237/titles.json`.

## 48. Titoli giapponesi riconosciuti dalla sigla del set (registrato l'8 novembre 2026, prima del codice; D238 a)

**Domanda.** Se un titolo senza "Japanese" che contiene la sigla di un set giapponese (D238 a) si legge come giapponese, cambia la lettura delle carte del catalogo, inglesi e giapponesi, e i titoli in più sono della carta giusta?

**Dati e criteri.** Tutti i titoli delle vendite tcgcharts e dello storico lungo, inglesi e giapponesi, catalogo di oggi, regole accese fino alla D236. A1: nessun titolo che oggi va a una carta del catalogo cambia carta; A2: nessuno diventa ambiguo o non riconosciuto; A3: dei titoli in più, campione di 40 letto a mano, tutti della carta giusta.

**Adozione.** Se A1–A3 passano la regola si accende; altrimenti resta spenta.

## 49. Numero senza # né / nei titoli giapponesi (registrato l'8 novembre 2026, prima del codice; D238 b)

**Domanda.** Come il §46, per i titoli giapponesi (D238 b), con la regola §48 accesa in tutti e due i casi se ha passato la sua prova.

**Dati e criteri.** Tutti i titoli giapponesi (con la definizione in uso dopo il §48). B1: nessun titolo che oggi va a una carta del catalogo cambia carta; B2: nessuno diventa ambiguo o non riconosciuto; B3: dei titoli in più, campione di 40 letto a mano, tutti della carta giusta.

**Adozione.** Se B1–B3 passano la regola si accende; altrimenti resta spenta.

**Esito §48 (8 novembre 2026): non superato, la regola resta spenta.** 227.919 titoli. A1 no: 48 titoli di carte inglesi del 151 passano alla stampa giapponese (Bulbasaur 166/165, Charmander 168/165, Wartortle 171/165: il 151 inglese e il giapponese SV2a hanno gli stessi numeri e molti venditori di carte inglesi scrivono "SV2a"); A2 no: 18 titoli inglesi persi; 639 titoli in più. Risultati in `results/d238/setcode.json`.

## 48b. Sigla del set giapponese, solo quando il titolo non è di una carta inglese (registrato l'8 novembre 2026, prima del codice; D238 a, variante)

**Domanda.** Come il §48, ma la sigla rende giapponese un titolo solo se il titolo non va a nessuna carta inglese del catalogo, e la sigla SV2a non conta (stessi numeri del 151 inglese).

**Dati e criteri.** Gli stessi del §48 (A1–A3, campione di 40).

**Adozione.** Se A1–A3 passano la variante si accende; altrimenti la regola resta spenta.

**Esito §48b (8 novembre 2026): superato, la variante si accende.** 227.919 titoli. A1 sì (0 titoli cambiano carta), A2 sì (0 persi o ambigui), A3 sì: 569 titoli in più; letti a mano i 40 del campione, tutti della carta giusta e di set solo giapponesi o con numeri diversi dall'inglese (Crimson Haze SV5a, Raging Surf SV3a, Shiny Treasure SV4a, Dream League SM11b, Triplet Beat SV1a, Wild Force SV5K, Inferno X M2, Mega Dream M2a, Nihil Zero M3). Risultati in `results/d238/setcode_b.json`. Visto durante la lettura, fuori dal campione: un titolo coreano con "Kor." o "(KR)", scartato dalla via inglese, per la sigla arriva alla via giapponese, che quelle sigle non le scarta (D239).

## 50. Sigle coreane nei titoli giapponesi (registrato l'8 novembre 2026, prima del codice; D239)

**Domanda.** Se la via giapponese scarta anche le sigle coreane brevi ("Kor", "Kor.", "KR", "(KR)"), quanti titoli oggi letti si perdono, e sono davvero coreani?

**Dati e criteri.** Tutti i titoli letti dalla via giapponese, con le regole accese fino al §48b. K1: nessun titolo cambia carta; K2: tutti i titoli che si perdono, letti a mano (o un campione di 40 se sono di più), sono di carte coreane.

**Adozione.** Se K1 e K2 passano la regola si accende; altrimenti resta spenta.

**Esito §50 (8 novembre 2026): superato, la regola si accende.** 227.919 titoli. K1 sì (0 titoli cambiano carta); K2 sì: si perdono 4 titoli, letti a mano, tutti coreani ("SV5A-Crimson Haze … Greninja ex PSA 9 Kor.", "Mega Dream - M2A KR #199/193 Psyduck", "Inferno X- M2 KR Mega Charizard X ex #094/080"). Risultati in `results/d238/kor.json`.

**Esito §49 (8 novembre 2026): superato, la regola si accende.** 27.290 titoli giapponesi (definizione del §48b). B1 sì (0 titoli cambiano carta), B2 sì (0 persi o ambigui), B3 sì: 1.003 titoli in più; letti a mano i 40 del campione, tutti della carta giusta (per esempio "Japanese Basic 6 Charizard-Holo", "Jungle Snorlax 143", "Gym 2 59 Blaine's Arcanine", "SV4a Charizard ex 349 SAR", "M2a-Mega Dream 199 Psyduck", "Fusion Arts 106 Mew V"; nei set vintage il numero è quello del Pokédex, come nel catalogo). Risultati in `results/d238/bare.json`.

## 51. Indice generale a quote per era (registrato il 9 novembre 2026, prima del codice; D245)

**Domanda.** Un generale con 12 voci per era (cinque ere inglesi, 60 voci) rappresenta il mercato inglese meglio del generale di oggi (le 60 voci più vendute), senza diventare instabile?

**Dati.** Lo stesso passaggio del sito (vendite con lo storico lungo, motore v1.20, `SLABWISE_INDEX_SELF=1`), sulle settimane dalla base comune degli indici (D121) a oggi. Si calcolano: il generale attuale (A), il generale a quote (Q) e la media semplice dei cinque indici d'era pubblicati (M, ogni era pesa uguale). Q usa le stesse regole di idoneità del paniere (D136, D169: almeno 6 vendite genuine nelle 13 settimane, ribilanciamento ogni 13 settimane, una voce per combinazione carta-voto); se un'era ha meno di 12 voci idonee, i posti liberi vanno alle altre ere in proporzione alle loro voci idonee.

**Criteri.**
- **Q1 rappresentanza**: a ogni ribilanciamento ogni era con almeno 12 voci idonee ha **almeno** 12 voci in Q. *(Correzione del 9 novembre 2026, prima della prova sui dati veri: la prima scrittura diceva "12 voci", in contraddizione con la regola dei posti liberi registrata nello stesso paragrafo, che ne dà di più alle ere grandi quando un'era piccola non arriva a 12; trovata provando il codice su un campione di 120 carte, non sui dati della prova.)*
- **Q2 vicinanza al mercato delle ere**: la mediana, su tutte le settimane, di |rendimento a 13 settimane di Q − quello di M| è minore della stessa misura per A.
- **Q3 stabilità**: la volatilità di Q (variazioni settimanali in log, ultime 26 settimane, ×√52) non supera 1,5 volte quella di A.
- **Q4 niente salti**: nessuna variazione settimanale di Q oltre ±15%.

**Adozione.** Se Q1–Q4 passano, il generale del sito diventa Q (stesso nome, stessa base comune; la pagina dell'indice spiega le quote). Altrimenti resta A e il risultato si riporta.

**Esito §51 (9 novembre 2026): non superato, il generale resta com'è.** 150 settimane confrontate (run 42603210249, `results/ix_quota/summary.json`). Q1 sì (all'ultimo ribilanciamento 12 voci per ognuna delle cinque ere, idonee da 149 a 312). Q2 sì: scarto mediano dal mercato delle ere 1,0% per Q contro 11,8% per A. **Q3 no**: volatilità di Q 22,4% contro 8,6% di A (soglia 1,5×, cioè 12,9%). Q4 sì (variazione settimanale massima 8,7%). Solo riportato: nelle ultime 13 settimane A −17,8%, Q +19,0%, media delle ere +19,4%; oggi il paniere di A ha 53 voci Contemporanee e 7 Moderne.

## 52. Generale a quote per era, prova prospettica con la volatilità misurata contro le ere (registrato il 9 novembre 2026, prima dei dati che giudica; D249)

**Perché.** Il §51 non è passato per la volatilità (Q3): il confronto era con il generale di oggi, che è quasi tutto Contemporanea e quindi poco volatile per costruzione. Oscar: "parliamo di carte, è normale avere volatilità alta… proporzionerei l'indice rispetto a questa cosa". Una soglia nuova scelta dopo aver visto il §51 non può decidere sui dati già visti: questa prova giudica solo le settimane che arrivano **dopo il 9 novembre 2026**.

**Bracci.** A: generale di oggi (D169). **Q**: 12 voci per era, pesi uguali (il §51). **R**: 12 voci per era, ma ogni era pesa in proporzione inversa alla volatilità del suo indice nelle 52 settimane prima del ribilanciamento (pesi delle ere che sommano a 1, dentro l'era pesi uguali); con meno di 26 settimane d'indice l'era pesa come in Q. M: la media semplice dei cinque indici d'era, come nel §51.

**Dati.** Lo stesso passaggio del sito; si guardano solo le settimane dal 13 novembre 2026 al 29 gennaio 2027 (12 settimane). Si giudica il 1° febbraio 2027.

**Criteri** (per Q e per R):
- **P1 rappresentanza**: a ogni ribilanciamento ogni era con almeno 12 voci idonee ha almeno 12 voci.
- **P2 vicinanza al mercato delle ere**: mediana di |rendimento a 4 settimane del braccio − quello di M| minore della stessa misura per A.
- **P3 volatilità proporzionata**: volatilità del braccio (variazioni settimanali in log, ×√52) non oltre 1,5 volte quella di M nelle stesse settimane.
- **P4 niente salti**: nessuna variazione settimanale oltre ±15%.

**Adozione.** Tra i bracci che passano P1–P4, quello con P2 più basso diventa il generale del sito. Se nessuno passa, resta A. *Aggiornamento (9 novembre 2026, D250, prima dei dati che giudica): Q è adottato subito per decisione di Oscar; il §52 diventa la sua verifica obbligatoria. Se Q passa resta; se R passa con P2 più basso, si passa a R; se nessuno passa, si corregge con una nuova prova, non si torna ad A.*

## 53. Indice Giappone a quote per era (registrato il 9 novembre 2026, prima del codice; D251)

**Domanda.** Un indice Giappone con posti uguali per era (20 voci divise tra le ere giapponesi presenti nel paniere idoneo) racconta il mercato giapponese meglio dell'indice di oggi (le 20 voci giapponesi più vendute), senza essere più agitato del mercato delle ere giapponesi?

**Dati.** Lo stesso passaggio del sito (vendite con lo storico lungo, motore v1.20). Si calcolano: l'indice Giappone di oggi (A), quello a quote (Q, `EraIndex(quota=…)` con le ere di `series_of` per le carte giapponesi, promo comprese come oggi) e M, la media semplice degli indici delle ere giapponesi (stesse regole, 20 voci per era). Settimane dalla base comune degli indici (D121).

**Criteri.**
- **J1 rappresentanza**: a ogni ribilanciamento ogni era giapponese con almeno 5 voci idonee ne ha almeno 5 in Q.
- **J2 vicinanza al mercato delle ere**: mediana di |rendimento a 13 settimane di Q − quello di M| minore della stessa misura per A.
- **J3 volatilità proporzionata**: volatilità di Q (variazioni settimanali in log, ultime 26 settimane, ×√52) non oltre 1,5 volte quella di M nelle stesse settimane.
- **J4 niente salti**: nessuna variazione settimanale di Q oltre ±15%.

**Adozione.** Se J1–J4 passano, l'indice Giappone del sito diventa Q. Altrimenti resta A e il risultato si riporta.

**Esito §53 (9 novembre 2026): superato, l'indice Giappone diventa a quote per era.** 150 settimane (run 42626137100, `results/ix_ja/summary.json`). J1 sì (all'ultimo ribilanciamento 5 voci per Contemporanea, Moderna, Vintage e Di mezzo, idonee 141, 112, 57 e 13). J2 sì: scarto mediano dal mercato delle ere giapponesi 2,3% per Q contro 9,3% per A. J3 sì: volatilità 13,4% contro 12,7% della media delle ere (soglia 19,1%; A 17,1%). J4 sì (settimana peggiore 10,1%). Solo riportato: ultime 13 settimane A −24,7%, Q −21,8%, media delle ere −13,2%; il paniere di A era tutto Contemporanea.

## 54. La Contemporanea in due ere (registrato il 9 novembre 2026, prima del codice; D253)

**Domanda.** Spada e Scudo (set swsh, cel) e Scarlatto e Violetto con Mega Evoluzione (set sv, me) si muovono come un mercato solo o come due? Se sono due, conviene dividerli, purché ciascuno abbia abbastanza voci e non diventi rumore.

**Dati.** Lo stesso passaggio del sito (motore v1.20, storico lungo). Si calcolano l'indice Contemporanea di oggi (C) e due indici con le stesse regole (20 voci, D169): SS (swsh, cel) e SV (sv, me); promo fuori come oggi. Settimane dalla base comune degli indici (D121).

**Criteri.**
- **E1 mercati diversi**: la correlazione tra le variazioni settimanali (in log) di SS e SV è sotto 0,8.
- **E2 abbastanza voci**: all'ultimo ribilanciamento SS e SV hanno ciascuno almeno 20 voci idonee.
- **E3 niente rumore in più**: la volatilità di SS e quella di SV (ultime 26 settimane, ×√52) non superano 1,5 volte quella di C.
- **E4 niente salti**: nessuna variazione settimanale di SS o SV oltre ±15%.

**Adozione.** Se E1–E4 passano: sei ere sul sito (Vintage, Classica, Di mezzo, Moderna, Spada e Scudo, Scarlatto e Violetto), con indici, riquadri e schede; lo SlabDex con 10 voci per era (stessa regola di D250). Le stampe giapponesi seguono la stessa divisione (s* → Spada e Scudo, sv*/m* → Scarlatto e Violetto). Altrimenti la Contemporanea resta una e il risultato si riporta.

**Esito §54 (9 novembre 2026): non superato, la Contemporanea resta una.** 150 settimane (run 42645338705, `results/era_split/summary.json`). E1 sì: correlazione tra Spada e Scudo e Scarlatto e Violetto 0,68. E2 sì: 91 e 221 voci idonee. **E3 no**: volatilità di Scarlatto e Violetto 15,2% contro la soglia di 14,3% (1,5 × 9,55% della Contemporanea); Spada e Scudo 7,8%. E4 sì (settimana peggiore 10,2%). Solo riportato: ultime 13 settimane Contemporanea −28,3%, Spada e Scudo −14,2%, Scarlatto e Violetto −40,0%.

## 55. Verifica prospettica delle sei ere (registrata il 9 novembre 2026, prima dei dati che giudica; D255)

Le due ere nuove sono in uso da subito (D255, eccezione di P12). Si giudicano solo le settimane dal 13 novembre 2026 al 29 gennaio 2027, il 1° febbraio 2027.
- **V1 mercati diversi**: correlazione tra le variazioni settimanali (in log) di Spada e Scudo e di Scarlatto e Violetto sotto 0,8.
- **V2 abbastanza voci**: a ogni ribilanciamento ciascuna delle due ha almeno 20 voci idonee.
- **V3 niente salti**: nessuna variazione settimanale di una delle due oltre ±15%.
- **V4 volatilità**: la volatilità di Spada e Scudo non oltre 1,5 volte quella della media delle sei ere; per Scarlatto e Violetto, ancora in stampa, solo riportata.

Se V1–V3 passano, restano sei ere. Se non passano, si corregge con una nuova prova (per esempio confini diversi), senza tornare automaticamente a cinque.

## 56. Assegnazione delle fonti salvo contraddizioni (registrato il 10 novembre 2026, prima del codice; D258)

**Domanda.** Se teniamo la carta che i fornitori di tcgcharts assegnano a una vendita, scartandola solo quando il titolo la contraddice, recuperiamo le vendite giuste senza far entrare vendite sbagliate?

**Dati.** Le vendite PSA dell'ultimo anno nello storico privato (`history.json.gz`, non escluse da tcgcharts). Regola di oggi (O): la vendita entra se `match_title` dà la carta assegnata. Regola nuova (N): `accept_assigned(titolo, carta)`.

**Criteri.**
- **A1 errori**: su 100 titoli scelti a caso tra quelli che N tiene e O no, letti a mano, al massimo 5 sono un'altra carta, un'altra stampa (1st Edition, Shadowless, altra lingua) o un lotto.
- **A2 niente perso**: nessuna vendita tenuta da O viene scartata da N.
- **A3 copertura**: N tiene almeno il 95% delle vendite PSA dell'ultimo anno.

**Adozione.** Se A1–A3 passano, N vale per il motore (`tcgcharts_rows`) e per la misura d'ingresso (D232), e la quota di titoli coerenti della misura d'ingresso si calcola con N.

**Esito §56 (10 novembre 2026): superato, si adotta.** 434.399 vendite PSA dell'ultimo anno (`results/d258/`). A3 sì: la regola nuova tiene il 96,9% (oggi 86,5%); 45.540 vendite in più. *Correzione dello stesso giorno, prima dell'adozione: un segno di giapponese ("JPN") su una carta inglese ora scarta la vendita (trovato dal test automatico: "Pokémon GO JPN Radiant Charizard" assegnata alla carta inglese); regola più severa, 90 vendite in meno, A2 e A3 ricalcolati e ancora superati; la lettura A1 resta quella del primo campione, da cui questa correzione può solo togliere.* A2 sì: nessuna vendita tenuta oggi viene scartata. A1 sì: dei 100 titoli letti a mano tra quelli in più, 4 sono sbagliati (n. 1 un set di due carte giapponesi; n. 47 la promo SWSH050 assegnata a Champion's Path 74; n. 76 tre carte Pokémon GO insieme assegnate a Southern Islands 4; n. 88 "Secret Charizard V" assegnata alla Charizard VMAX 74), limite 5. Scartate dalla regola nuova: 5.572 escluse, 2.972 giapponesi senza segno di giapponese, 2.927 con un numero diverso, 1.285 di un'altra carta, 251 ambigue, 210 di un'altra stampa.

## 57. Il motore con le ere del sito (registrato l'11 novembre 2026, prima del codice; D260)

**Domanda.** Se il fattore comune di mercato lavora sulle sei ere del sito invece che su tre gruppi, il valore segue più da vicino le ere che si muovono in fretta, senza peggiorare il resto?

**Bracci.** R: motore del sito (v1.20, tre gruppi). **F**: gruppi = Vintage, Classica, Di mezzo, Moderna, Spada e Scudo, Scarlatto e Violetto (`series_of`; le giapponesi con la loro era, come oggi con i tre gruppi). **G**: come F, ma le giapponesi in due gruppi propri (moderne: sv*, m*, s*, sm*, xy*, bw*; vecchie: le altre). Tutto il resto identico; i parametri si ricalibrano con le stesse regole.

**Dati.** Le vendite con lo storico lungo (come §37, §40); fase R come sempre.

**Criteri** (per F e per G, contro R):
- **Y1** R1 = 0. **Y2** E2r al massimo 3 voci e non più di R. **Y3** errore di fase R: limite superiore dell'intervallo al 95% della differenza ≤ +0,2 punti. **Y4** copertura non sotto quella di R meno 1 punto e non sopra il maggiore tra 85% e la copertura di R. **Y5**, **Y6** come nel §40 (voci nascoste; voci lontane dalla mediana a 90 giorni).
- **Y7 ritardo** (nuovo): sulle vendite di fase R comuni ai due bracci, nelle ultime 26 settimane, per ogni casella (era del sito, settimana) con almeno 30 vendite si prende la mediana di (prezzo − previsione) in log; L = media dei valori assoluti di queste mediane. Si chiede L del braccio ≤ 0,8 × L di R, e che nelle due ere dove R ha L più alto la L dell'era scenda.

**Adozione.** Tra i bracci che passano Y1–Y7, quello con L più basso diventa il motore del sito (v1.22). Se nessuno passa, resta la v1.20 e si riporta tutto.

**Esito (11 novembre 2026, D264): non adottato.** F e G passano Y3, Y5, Y6; non passano Y1 (1 contro 0 richiesto; R ne ha 2), Y2 (E2r 30 e 18; R 30), Y4 (copertura 85,76% e 85,74%, tetto 85,73%) e Y7 (L 0,0328 e 0,0327 contro 0,8 × 0,0367 = 0,0294; nelle due ere peggiori L scende). Resta la v1.20.

## 58. Panieri più grandi: 30 o 40 voci per era (registrato l'11 novembre 2026, prima del codice; D263)

**Domanda (Oscar).** "Dovremmo capire come omogeneizzare questi dati per tutte le ere, la disparità di mole di vendita per i vari indici mi spaventa." L'11 novembre il margine al 95% del rendimento a 4 settimane (1,96 × dev. standard delle variazioni delle voci ÷ √20) va da ±3,1 punti (Spada e Scudo) a ±14,1 (Di mezzo); voci idonee per era tra 166 (Spada e Scudo) e 516 (Giappone).

**Varianti.** Stesso algoritmo e stesse misure del §31 (peso uguale, concatenato, ribilanciamento ogni 13 settimane, almeno 6 vendite credibili, tutto lo storico, motore del sito dopo l'esito del §57); per gli indici d'era e Giappone K = 20 (oggi), 30, 40; generale invariato (60, a quote).

**Misure.** Q1, Q2, Q3 come nel §31 (coppie di rivendite dello stesso cert). In più **Q4 margine**: per ogni era e ogni ribilanciamento delle ultime 52 settimane, 1,96 × dev. standard delle variazioni in log a 4 settimane delle voci del paniere ÷ √voci; si prende il massimo sulle ere della mediana nel tempo.

| # | Criterio, per una variante contro K = 20 | Soglia |
|---|---|---|
| Q1 | riduzione dell'errore | non più bassa di quella di K = 20 meno 0,01 |
| Q2 | pendenza | tra 0,70 e 1,30, estremo inferiore dell'intervallo oltre 0,30 |
| Q3 | rumore | non oltre quello di K = 20 più 10% |
| Q4 | margine massimo sulle ere | più basso di quello di K = 20 |

Si adotta la K più grande che passa Q1–Q4 (prima 40, poi 30). Se nessuna passa, resta 20. Solo riportato: carte diverse per paniere e vendite a 90 giorni dietro ogni paniere, per era. Script `scripts/index_k_test.py` con `VARIANTS=K20:20:60,K30:30:60,K40:40:60`, workflow `prova-indici.yml`; risultati in `results/index_k58/summary.json`.

**Esito (11 novembre 2026, D268): K = 40 adottata.** Corsa 43026175927. Q1 riduzione dell'errore 0,312 (K20), 0,342 (K30), 0,373 (K40); Q2 pendenza 1,02 / 1,08 / 1,15, estremi inferiori 0,87 / 0,91 / 0,95; Q3 rumore 0,0176 / 0,0173 / 0,0174; Q4 margine massimo sulle ere 7,6 / 5,6 / 4,4 punti (Scarlatto e Violetto il più alto in tutte; Di mezzo 5,4 / 4,1 / 3,5). K30 e K40 passano tutto; per regola si adotta la più grande. Carte diverse per paniere con K40: Classica 29, Di mezzo 22, Vintage 34, Moderna 39, Spada e Scudo 40, Scarlatto e Violetto 40, Giappone 36.

## 59. Indici fatti con un voto solo: PSA 10, PSA 9, PSA 8 (registrato l'11 novembre 2026, prima del codice; D266; solo riportato)

**Domanda (Oscar).** "Se invece del PSA 10 basassimo… la gran parte del mercato scambia i PSA 9… vorrei capire se con indici con carte PSA 9 ci fossero degli scostamenti significativi tra gli indici, e me lo aspetto."

**Cosa si calcola.** Per ogni era e per il Giappone, oltre all'indice in uso (voci di ogni voto, D169, D252), tre indici con le stesse regole (20 voci, almeno 6 vendite credibili in 13 settimane, ribilanciamento ogni 13 settimane, pesi uguali, quote giapponesi del D252) ma con le sole voci PSA 10, PSA 9 o PSA 8 (con 40 voci per indice dopo il D268, come l'indice in uso). Motore del sito, storico lungo. Si riportano: rendimento a 13, 26 e 52 settimane di ogni indice; mediana, sulle settimane dal 5 gennaio 2024, della differenza assoluta tra il rendimento a 13 settimane dell'indice PSA 9 e del PSA 10 (e PSA 8 contro PSA 9); correlazione delle variazioni a 4 settimane; posti occupati all'ultimo ribilanciamento.

**Nessuna soglia, nessuna adozione:** è una misura per decidere se registrare una prova vera (per esempio indici per voto pubblicati, o un indice d'era a quote per voto, già provato nel §28 con un catalogo più piccolo). Script `scripts/ix_grade_test.py`, workflow `prova-indici-voto.yml`, risultati in `results/ix_grade/`.

**Esito (11 novembre 2026, D269), solo misura.** I voti si muovono insieme (correlazione delle variazioni a 4 settimane tra PSA 9 e PSA 10 da 0,85 Vintage a 0,97 Spada e Scudo) ma non della stessa misura: differenza mediana dei rendimenti a 13 settimane tra indice PSA 9 e PSA 10 da 4,4 punti (Classica) a 9,8 (Di mezzo) e 9,0 (Scarlatto e Violetto). A 52 settimane: Scarlatto e Violetto PSA 10 −31,7%, PSA 9 +14,7%, PSA 8 +12,4%; Vintage PSA 10 +172%, PSA 9 +104%, PSA 8 +88%; Spada e Scudo PSA 10 +1,3%, PSA 9 +14,4%, PSA 8 +28,0%; Classica PSA 10 +454%, PSA 9 +370%. Posti PSA 10 pieni ovunque tranne Di mezzo (9 su 40) e Vintage (25 su 40): lì il PSA 10 si scambia poco.

## 60. Aggiunta di carte senza ricostruire (registrato l'11 novembre 2026, prima del codice; D270)

**Domanda (Oscar).** "Dobbiamo arrivare al punto in cui la ricostruzione non serve praticamente più perché aggiungiamo solo carte nuove."

**Variante I (incrementale).** Quando entrano carte nuove, il motore riparte dall'ultimo stato salvato (D244) con i fattori d'era e i parametri condivisi fermi, e calcola solo le carte nuove (le loro vendite, il loro storico, i loro voti); le carte già nel catalogo non si ricalcolano. La ricostruzione completa resta una volta al mese e quando il catalogo cresce di un quarto (D265), ed è lei il campione.

**Prova.** Su tre gruppi di carte entrate davvero (quelle del 10 e dell'11 novembre e le prossime 20), si confronta I con la ricostruzione completa sugli stessi dati.

| # | Criterio | Soglia |
|---|---|---|
| I1 | carte già nel catalogo | valori identici a prima dell'aggiunta (per costruzione; si controlla) |
| I2 | carte nuove, errore rispetto alla ricostruzione completa | mediana dello scarto assoluto del valore ≤ 2%, 95° percentile ≤ 10% |
| I3 | carte nuove, SlabRange | copertura delle vendite delle ultime 13 settimane non più bassa di quella della ricostruzione completa meno 2 punti |
| I4 | tempo | sotto i 10 minuti per 20 carte |

Si adotta se I1–I4 passano su tutti e tre i gruppi. Fino ad allora ogni ingresso ricostruisce tutto, con il riavvio dagli stati salvati (D246).


## 61. SlabRange per carta, rumore per carta, fattore per voto, eccezioni dei dati (registrato il 12 novembre 2026, prima del codice; D274)

**Domanda (Oscar).** "Non possiamo (solo dove serve) normalizzare tutto per avere delle comparazioni reali?" Diagnosi nel D274.

**Eccezioni dei dati (si applicano a tutte le varianti, campione compreso, e si riporta il campione con e senza).** Una vendita è sospetta quando il suo prezzo dista più di 5 volte (sopra o sotto) dalla mediana delle altre vendite della stessa carta × voto nelle 26 settimane prima e dopo, con almeno 3 altre vendite. *Corretto il 12 novembre, prima del codice e prima di vedere i risultati (D275):* la prima stesura divideva tutto lo storico in due gruppi di prezzo, e così avrebbe segnalato le carte salite davvero negli anni. Le vendite sospette entrano nel registro delle eccezioni come proposte; pesano zero solo quando Oscar le conferma (D275). Nella prova si usano le eccezioni confermate al momento della prova, e si riporta quante voci e quante vendite sono segnalate e confermate per era.

**Varianti.**

| | Cosa cambia |
|---|---|
| A | campione: il motore in uso (v1.20) |
| B | SlabRange per carta × voto: deviazione degli scarti tra vendita e valore della settimana prima sulle vendite delle 52 settimane precedenti, ristretta verso quella della sua era × fascia di voto con peso n/(n+10); il valore non cambia |
| C | B, e il rumore delle vendite nel modello per carta × voto con la stessa stima ristretta, al posto del solo rumore d'era |
| D | C, e il fattore d'era diviso per fascia di voto: PSA 10, PSA 9, PSA 8 e sotto, ciascuno legato a quello dell'era con la stessa forza del legame tra ere |

Tutte le stime usano solo dati fino al giorno del valore (P11). Il 10 di n/(n+10) è fissato qui e non si tocca dopo i risultati.

**Prova.** Motore del sito, storico lungo, vendite reali con la metrica della vendita successiva; valutazione sulle vendite dal 1º novembre 2025 con probabilità di essere genuine ≥ 0,5. Fasce di volatilità: terzili della deviazione stimata al momento della vendita.

| # | Criterio | Soglia |
|---|---|---|
| S1 | copertura dello SlabRange, in totale | tra 78% e 82% |
| S2 | copertura per terzile di volatilità | ogni terzile tra 75% e 85% |
| S3 | la forchetta segue la carta | correlazione di rango tra larghezza della forchetta e scarto assoluto della vendita ≥ campione + 0,10 |
| S4 | errore sulla vendita successiva | mediana dell'errore assoluto non più alta del campione di oltre l'1% relativo, in totale e in ogni fascia di liquidità (P12) |
| S5 | distorsione per era × voto | media sulle celle era × fascia di voto (con almeno 200 vendite) del valore assoluto dello scarto mediano ≤ 75% di quella del campione (solo C e D) |
| S6 | ritardo | ritardo misurato come nel §57 non peggiore del campione |

B entra se passa S1–S4 e S6; C e D se passano anche S5. Tra le varianti che passano si adotta la più semplice che passa tutto; D solo se batte C su S5 di almeno 10 punti relativi. Per il D265 l'adozione vuole due giri di fila; il primo giro è questo, il secondo il giro mensile successivo con il catalogo cresciuto. Se nessuna passa, la frase del Metodo che dice che la forchetta si stringe con molte vendite concordi va corretta.

*Precisazioni del 13 novembre, prima di vedere qualsiasi risultato (D289).* Si corre prima la variante B, che non cambia i valori: se B passa, è la più semplice e il primo giro è chiuso; C e D si scrivono e si corrono solo se B non passa. "Deviazione degli scarti" = radice della media dei quadrati degli scarti (log vendita meno valore della settimana prima, con lo scarto di sede come nel campione), cioè attorno allo zero e non attorno alla loro media, perché la forchetta è centrata sul valore; vendite delle 52 settimane prima della settimana della vendita, esclusa quella settimana. Forchetta = valore ± 1,2816 deviazioni (80% normale), come il campione. Era = era del sito (con Giappone); fascia di voto: PSA 10, PSA 9, PSA 8 e sotto. La probabilità di essere genuina è quella del motore subito dopo la settimana della vendita. Terzili di S2: terzili della deviazione della variante giudicata. S4 e S6 per B valgono per costruzione (stessi valori). Codice: `scripts/slabrange_test.py`, workflow "Prova SlabRange".

*Esito della variante B, primo giro (13 novembre 2026, `results/slabrange/summary.json`).* 648.125 vendite giudicate (dal 1º novembre 2025, genuine ≥ 0,5). B **non passa**: S1 copertura 89,9% (campione 86,6%; serve 78–82%); S2 terzili 89,2%, 90,0%, 90,7% (servono 75–85%; il campione 88,5%, 89,7%, 81,6%); S3 correlazione 0,247 contro 0,158 del campione, serve almeno 0,258; S4 e S6 per costruzione. B rende la copertura molto più uniforme tra terzili e tra ere (Classica dal 75,6% all'86,3%, Di mezzo dal 70,3% all'84,5%) e la forchetta segue di più la carta, ma è troppo larga: gli scarti hanno code grosse e la deviazione attorno allo zero, moltiplicata per 1,2816, copre più dell'80%. Le soglie non cambiano. Segnalate dalla regola delle eccezioni 2.885 vendite (Giappone 921, Scarlatto e Violetto 502, Moderna 351, Spada e Scudo 334, Vintage 298, Classica 296, Di mezzo 183), confermate da Oscar 0: il campione con e senza eccezioni è lo stesso. Come previsto, si passa a C e D.

## 61b. SlabRange come le 8 vendite su 10 contate davvero (registrato il 13 novembre 2026, prima dei risultati sullo storico; D294)

**Perché.** La variante B del §61 segue la carta ma è troppo larga (copertura 89,9%): la deviazione degli scarti moltiplicata per 1,2816 suppone vendite distribuite come una normale, mentre le carte hanno code grosse. Oscar sceglie di misurare direttamente la distanza entro cui cadono 8 vendite su 10 (in termini da trading: un VaR storico per carta), al posto di C e D.

| | Forchetta |
|---|---|
| A | campione: il motore del sito (v1.20) con la sua forchetta |
| Q | valore ± h, con h = 80° percentile degli scarti assoluti della stessa carta × voto nelle 52 settimane prima della settimana della vendita, mescolato con lo stesso dell'era del sito × fascia di voto: (n q_carta + 10 q_gruppo) / (n + 10) |
| Q2 | valore + l fino a valore + u, con l e u = 10° e 90° percentile degli scarti con il segno, mescolati allo stesso modo, separatamente (la forchetta può essere storta) |

Scarto, era, fascia di voto, finestra, vendite giudicate e probabilità di essere genuina come nel §61 e nelle sue precisazioni. I valori non cambiano: S4 e S6 valgono per costruzione. Criteri del §61, invariati: S1 copertura tra 78% e 82%; S2 ogni terzile della larghezza tra 75% e 85%; S3 correlazione di rango tra larghezza e scarto assoluto ≥ campione + 0,10. Si adotta la più semplice che passa tutto (Q prima di Q2). Il 10 della mescolanza è quello del §61 e non si tocca. Per il D265 l'adozione vuole due giri; il secondo è il giro mensile. Prima della prova il codice è stato provato su 40 carte per controllarne il funzionamento (non conta come risultato). Codice: `scripts/slabrange_q_test.py`, workflow "Prova SlabRange".

*Esito, primo giro (13 novembre 2026, `results/slabrange/summary_Q.json`, D295).* 648.129 vendite giudicate. **Q2 passa tutto ed è adottata**; Q manca S1 per mezzo punto (82,5%). Q2: copertura 81,0% (campione 86,6%); terzili 80,3%, 80,9%, 81,8%; correlazione tra larghezza e scarto 0,307 (campione 0,158, soglia 0,258); larghezza mediana 0,368 in log contro 0,464 del campione, cioè forchette più strette di circa un quinto. Per era: Classica 74,0%, Di mezzo 75,8%, Giappone 80,3%, Moderna 80,3%, Scarlatto e Violetto 81,9%, Spada e Scudo 82,7%, Vintage 81,7%: le due ere vecchie restano un po' sotto, da guardare nel giro mensile (secondo giro, D265).

## 62. Nomi dei set giapponesi come sull'etichetta PSA (registrato il 12 novembre 2026, prima del codice; D278)

**Regola.** Per le carte giapponesi, il controllo del set (oltre a quello di oggi) accetta: (1) il titolo con "pokemon" o "pokémon" scritto come lo legge il nome del set registrato (rimedio al `pok\W*mon` del D153); (2) una tabella di nomi PSA per set del catalogo, `data/ja_set_psa.json`: Terastal Fest ex → terastal-festival-ex e sv8a; Pokemon Card 151 → pokemon-card-151 e sv2a; TAG TEAM GX All Stars → tag-team-gx-tag-all-stars; Nihil Zero → m3; MEGA Starter Set MEGA Gengar ex → mega-gengar-ex-starter-set-mega. Nome della carta e numero restano obbligatori come oggi. Interruttore `SLABWISE_JA_PSA`, spento fino all'esito.

**Dati e criteri.** Tutti i titoli delle vendite tcgcharts e dello storico lungo, e i titoli costruiti dalle aste Cardova (anno, set, numero, nome, attributo, voto), catalogo di oggi, regole in uso. P1: nessun titolo che oggi va a una carta del catalogo cambia carta; P2: nessuno diventa ambiguo o non riconosciuto; P3: dei titoli in più, campione di 40 letto a mano, tutti della carta giusta.

**Adozione.** Se P1–P3 passano la regola si accende; altrimenti resta spenta. Script `scripts/ja_psa_test.py`, risultati in `results/ja_psa/`.

**Esito §62 (12 novembre 2026): P2 non superato, la regola resta spenta in attesa di Oscar.** 424.639 titoli distinti (tcgcharts e Cardova). P1 sì: nessun titolo cambia carta. P2 no: 10 titoli diventano ambigui; sono tutti lotti di 2–3 carte del 151 ("Charmander 168/165 Squirtle 170/165 … Set"), che oggi vanno per sbaglio a una carta sola (sv2a-168 o sv2a-171). P3 sì: i 40 titoli in più letti a mano sono tutti della carta giusta. 1.123 titoli in più, soprattutto Terastal Fest ex, Pokemon Card 151, Pokemon GO e TAG TEAM GX All Stars. Risultati in `results/ja_psa/result.json`.

**§62, decisione di Oscar (12 novembre 2026, D281):** regola accesa con l'eccezione del D250. Verifica prospettica il 26 novembre 2026: 40 titoli riconosciuti grazie alla regola nelle due settimane, letti a mano; almeno 38 della carta giusta, altrimenti si spegne.

## 63. Nome del Pokémon nelle vendite assegnate dalle fonti (registrato il 12 novembre 2026, prima del codice; D281)

**Domanda.** Le vendite che i fornitori di tcgcharts legano a una carta e che il titolo non contraddice (D258) entrano oggi anche quando il titolo è di un'altra carta che non è nel catalogo: Phione e Castform sul Togepi di Southern Islands, il mazzo dei Mondiali 2006 sul Lugia ex, la promo Mewtwo del 151 sul Mewtwo LV.X DP28, la promo dei Mondiali 2008 sul Mew Gold Star. Se chiediamo che il titolo contenga il nome del Pokémon della carta e non parli di prodotti diversi, togliamo queste vendite senza perdere quelle giuste?

**Regola.** Una vendita assegnata dalla fonte (non riconosciuta dal lettore) entra solo se (a) il titolo contiene il nome della carta come lo legge il catalogo (per le giapponesi: il nome inglese o giapponese della carta) e (b) non contiene "world championship(s)", "worlds" seguito da un anno, "svp", "ultra premium", "upc". Interruttore `SLABWISE_ASSIGN_NAME`, spento fino all'esito.

**Dati.** Storico lungo e vendite tcgcharts di oggi, catalogo di oggi.

| # | Criterio | Soglia |
|---|---|---|
| N1 | vendite tolte, campione di 40 letto a mano | almeno 36 di un'altra carta o di un altro prodotto |
| N2 | vendite assegnate che restano | almeno l'85% di quelle di oggi |
| N3 | carte che scendono sotto la soglia d'ingresso (10 vendite in un anno) | al massimo il 2% delle carte del catalogo |
| N4 | motore del sito sulla vendita successiva, metrica §61 | errore mediano non più alto di oggi di oltre l'1% relativo; copertura dello SlabRange non più lontana dall'80% di oggi |

**Adozione.** Se N1–N4 passano la regola si accende. Script `scripts/assign_name_test.py`, risultati in `results/assign_name/`.

## 64. Set giapponesi stampati solo in prima edizione (registrato il 13 novembre 2026, prima del codice; D282)

**Domanda.** La Charizard dell'Expansion Pack 20th Anniversary (CP6) non entra: il 42% dei suoi titoli "contraddice" la carta. Letti a mano, sono tutti suoi: il set esiste solo in prima edizione, quindi i titoli dicono "1st Edition", e la regola del D258 lo legge come una stampa diversa; e quasi nessuno scrive "Expansion Pack", ma "20th Anniversary" o "CP6".

**Regola.** (1) Per i set giapponesi stampati solo in prima edizione (`data/ja_first_edition_only.json`; oggi: expansion-pack-20th-anniversary) "1st Edition" non è una stampa diversa. (2) Nomi del set: "CP6" e "20th Anniversary" (o "20th Anniv", "20th Anv") valgono come Expansion Pack 20th Anniversary nella tabella del §62. Interruttore `SLABWISE_JA_1ST`, spento fino all'esito.

**Dati e criteri.** Come il §62 (stessi titoli, stesso script con la regola spenta e accesa): P1 nessun titolo cambia carta; P2 nessuno diventa ambiguo o non riconosciuto; P3 dei titoli in più, 40 letti a mano, tutti della carta giusta. In più P4: la quota di titoli che contraddicono la Charizard #11 scende sotto il 40%.

**Esito §64 (13 novembre 2026): adottata.** 424.639 titoli: P1 nessun titolo cambia carta; P2 nessuno diventa ambiguo o non riconosciuto; P3 i 20 titoli in più (tutti delle sei 20th Anniversary già nel catalogo) letti a mano, tutti giusti; P4 sulle 680 vendite dell'anno della Charizard #11 i titoli che la contraddicono scendono dal 54% al 5%, i riconosciuti dal lettore da 7 a 393. Risultati in `results/ja_1st/result.json`.

**Esito §63 (13 novembre 2026): N1 non superato, la regola resta spenta.** Sullo storico (1.699.839 vendite assegnate): N2 sì (resta il 99,6%; tolte 7.296, di cui 6.880 per nome assente e 416 per altro prodotto); N3 sì (una carta sola scende sotto la soglia, ja:play-promos-30). N1 no: delle 40 vendite tolte lette a mano, solo 2 sono di un'altra carta o prodotto. Le altre 38 sono giuste: il nome della carta non è riconosciuto quando è scritto in giapponese per gli allenatori e per i Pokémon che il dizionario delle specie non copre (マリィ, リーリエ, トドロクツキ, カミツレ, ゼイユ), quando è abbreviato ("Reshrm. & Charzrd.", "Fa/M.Lpny & Jglypf") o scritto con un trattino ("Ho-Oh"), e quando la carta è davvero nata in una Ultra Premium Collection (Moltres ex di Destined Rivals). N4 non eseguito. Risultati in `results/assign_name/result.json`.

## 63b. Altro Pokémon nel titolo delle vendite assegnate dalle fonti (registrato il 13 novembre 2026, prima del codice; D285)

**Regola.** Come il §63 ma al contrario, dopo l'esito: una vendita assegnata dalla fonte e non riconosciuta dal lettore resta fuori solo se (a) il titolo nomina un'altra specie di Pokémon (dizionario delle specie in inglese e in giapponese, parola intera) e non nomina la carta, oppure (b) parla di un altro prodotto (world championships, "svp", ultra premium/upc) che non è quello della carta. Un titolo che non nomina nessuna specie riconoscibile resta. Stesso interruttore `SLABWISE_ASSIGN_NAME`.

**Criteri.** Gli stessi del §63 (N1 almeno 36 su 40 delle tolte di un'altra carta o prodotto; N2 almeno l'85% delle assegnate resta; N3 al massimo il 2% delle carte scende sotto la soglia d'ingresso; N4 motore non peggiore), stesso script.

**§63b, primo giro (13 novembre 2026): N1 non superato per un errore del codice, non della regola.** N2 99,4%, N3 7 carte (0,65%). Delle 40 tolte lette a mano quasi tutte erano della carta giusta (Charizard GX SV49, Espeon GX SV60, Greninja GX SV56, Latias EX, Mew EX): i nomi del catalogo scritti col trattino ("charizard\-gx") non venivano spezzati, quindi il nome della carta risultava assente. Corretto lo spezzamento al trattino; soglie e regola invariate; secondo giro sullo stesso storico.

**§63b, secondo giro (13 novembre 2026): N1 non superato, la regola resta spenta.** N2 99,96% (tolte 738: 322 altro Pokémon, 416 altro prodotto), N3 nessuna carta sotto soglia. N1: delle 40 tolte lette a mano 18 sono sicuramente di un'altra carta o prodotto (promo dei Mondiali, Mewtwo del 151 UPC, Gardevoir RC30 su RC32, Serperior su base1-6, Arceus/Giratina), 4 incerte, 18 giuste: "ブルーの探索" (Blue's Search) letta come la specie ブルー (Snubbull) per 9 vendite, "Mew Two EX", e il Moltres ex 229 di Destined Rivals che esce davvero nella Ultra Premium Collection (8 vendite). Non si fa un terzo giro sullo stesso campione: le correzioni si adatterebbero alle vendite già lette. Le vendite di altre carte restano al registro delle vendite sospette (D275), che le prende per prezzo, e alla revisione di Oscar.

**Esito §60 (13 novembre 2026): adottata.** Gruppo 3 (20 carte a caso fra quelle del 12 novembre): I1 nessuna voce vecchia diversa; I2 scarto mediano 0,19%, 95° percentile 2,3%; I3 copertura 79,6% contro 79,8%; I4 2 minuti e 16 secondi contro 13 minuti e mezzo della ricostruzione completa. Con il secondo giro sui gruppi 1 e 2 (D279), I1–I4 passano su tutti e tre i gruppi. Risultati in `results/incr/`.

## 65. SlabRange senza le vendite non credibili e con memoria più corta (registrato il 16 novembre 2026, prima del codice e dei risultati; D304)

**Perché.** Al 15 novembre 29 voti avevano lo Slabprice fuori dal proprio SlabRange e 15 voti di carte stabili (vendite a meno del 20% dal valore) una forchetta più larga di 3 volte: Charizard Base Unlimited PSA 10 da 9.033 a 60.837 dollari con valore 38.083, Lugia ex Unseen Forces PSA 10 da 17.161 a 301.349 con valore 102.740. Due cause viste sulle schede: (a) i percentili del §61b si calcolano su tutte le vendite, anche su quelle che il motore stesso giudica non genuine (Charizard PSA 10: 3 vendite su 15 a 32, 100 e 156 dollari, probabilità sotto 0,5); (b) nelle corse forti (Classica e Di mezzo, settembre–ottobre 2026) le vendite stanno per settimane sopra il valore della settimana prima, e 52 settimane ricordano a lungo quegli scarti.

| | Forchetta |
|---|---|
| Q2 | campione: §61b adottato (D295) |
| P | Q2 con i percentili (della carta × voto e dell'era × fascia) calcolati solo sulle vendite con probabilità di essere genuina ≥ 0,5, le stesse che si giudicano |
| P26 | P con le 26 settimane prima della vendita invece di 52 |

**Criteri.** S1, S2, S3 del §61b invariati (copertura 78–82%; ogni terzile della larghezza 75–85%; correlazione di rango tra larghezza e scarto ≥ quella di A + 0,10), più un criterio nuovo, scritto ora: **S7** lo Slabprice sta dentro la forchetta (limite basso ≤ 0 ≤ limite alto, in log) in almeno il 99% delle vendite giudicate. Si adotta la più semplice che passa tutto (P prima di P26); se nessuna passa resta Q2. Stesso campione A, stesse vendite giudicate (dal 1° novembre 2025, probabilità ≥ 0,5), stessa mescolanza con 10. Per il D265 l'adozione vuole due giri; il secondo è il giro mensile di dicembre insieme al §61b. Codice: `scripts/slabrange_p_test.py`, workflow "Prova SlabRange" con `prova = p`.

**Regola di presentazione, fuori dalla prova (D304).** Da subito, se una forchetta del §61b lascia fuori lo Slabprice, la scheda mostra la forchetta precedente (D224), che contiene sempre il valore; il controllo di coerenza C11 la verifica a ogni costruzione.

**Esito §65, primo giro (16 novembre 2026, `results/slabrange/summary_P.json`): P passa tutto.** 678.452 vendite giudicate. P (senza le vendite non credibili): copertura 79,5% (S1 sì), terzili 79,4%, 79,6%, 79,5% (S2 sì), correlazione 0,305 contro 0,159 del campione A (S3 sì), valore dentro la forchetta 99,56% (S7 sì); larghezza mediana 0,362 in log contro 0,370 di Q2, 90° percentile 0,556 contro 0,589 (le forchette più larghe si stringono di più). P26 manca S1 (77,5%). Q2 di riferimento: 80,4%, S7 99,57%. Per era P: Classica 69,7% e Di mezzo 70,8% restano sotto (la corsa di ottobre), le altre 78–81%. Per il D265 P entra se passa anche il secondo giro (giro mensile di dicembre); fino ad allora resta Q2 con la regola del D304.

**Esito §65, secondo giro (17 dicembre 2026, giro mensile di dicembre; `results/slabrange/summary_P.json`, 1.246.653 vendite giudicate dal 1° novembre 2025): P passa di nuovo tutto ed è confermata (D265).**
- S1, copertura: 78,3%.
- S2, terzili: 79,2%, 78,1%, 77,5%.
- S3, correlazione: 0,335 contro 0,215 del campione A.
- S7, valore dentro la forchetta: 99,6%.
- Larghezza mediana: 0,415 in log, contro 0,426 di Q2.
- Per era: Spada e Scudo 81,0%, Scarlatto e Violetto 80,1%, Moderna 78,6%, Giappone 77,0%, Vintage 76,7%, Di mezzo 70,7%, Classica 70,1%.

Classica e Di mezzo restano circa 10 punti sotto, come a novembre (69,7% e 70,8%): la corsa di ottobre non si è riassorbita. Va guardato a parte, con un criterio registrato prima. P26 manca di nuovo S1 (76,5%).

## 66. Titoli con un altro ente di grading e un voto (registrato il 16 novembre 2026, prima del codice e prima di leggere lo storico; D306)

**Domanda.** Le fonti di tcgcharts etichettano come PSA anche vendite che nel titolo nominano un altro ente (TAG, ACE, LCC, PCA, Beckett). Le vendite senza "PSA <voto>" nel titolo cadono già (il voto deve stare nel titolo, D258) e CGC, BGS e SGC sono già nelle parole escluse; restano i titoli che nominano PSA **e** un altro ente con un voto ("PSA 10 TAG 10", "PSA 8 Beckett 2.5", "PSA 10 + ACE 10"): lotti, o vendite in cui non si sa quale ente valga. Sulle vendite recenti (`sales.json`, guardate il 16 novembre prima di scrivere la regola) erano 7 su 217.545 tenute.

**Regola.** Un titolo che nomina un ente diverso da PSA seguito da un voto (CGC, BGS, Beckett, SGC, TAG, ACE, LCC, ARS, GMA, HGA, AGS, CGA, PCA; con "Gem Mint", "Pristine", "Mint", "NM-MT" o "Grade" facoltativi in mezzo) resta fuori, con il motivo "altro ente nel titolo". "Tag Team", "Tag Bolt" e simili non contano: serve il voto subito dopo. Vale per le vendite di tcgcharts (eBay e aste, inglesi e giapponesi) e per la raccolta eBay. Interruttore `SLABWISE_OTHER_GRADER`, spento fino all'esito.

**Dati e criteri.** Lo storico lungo di tcgcharts (`history.json.gz`, dal 1° luglio 2022), con la regola spenta e accesa, tolte le vendite già guardate di `sales.json`. G1: delle vendite tolte, lette a mano (tutte se sono al massimo 40, altrimenti 40 a caso), almeno il 90% sono lotti o vendite con un altro ente; G2: si toglie al massimo lo 0,1% delle vendite tenute; G3: nessuna carta del catalogo scende sotto la soglia d'ingresso (10 vendite PSA 7–10 in 365 giorni). Si adotta se passa tutto.

**Esito §66 (16 novembre 2026): adottata.** Storico lungo senza le vendite già guardate: 1.371.585 vendite tenute con la regola spenta, 141 tolte con la regola accesa (TAG 105, ACE 27, ARS 5, Beckett 2, AGS 1, HGA 1). G1 sì: delle 40 lette a mano 39 sono slab di un altro ente venduti "come un PSA" ("TAG 9 LIKE PSA 9", "ACE 10 = PSA 10", "TAG 10 RARER THAN A PSA 10", "Beckett 9.5 PSA10", "HGA10 … Custom Label") o titoli con due enti in cui non si sa quale valga; una sola è un PSA vero ("PSA 9 … (was ace 10)"), 97,5%. G2 sì: 0,010%. G3 sì: nessuna carta sotto la soglia d'ingresso. Risultati in `results/other_grader/result.json`.

## 67. Gemelle giapponesi dalle stampe che conosciamo già (registrato il 16 novembre 2026, prima del codice e dei risultati; D307)

**Domanda.** Al 16 novembre 482 carte inglesi su 820 non hanno la gemella collegata (circa metà della capitalizzazione). La ricerca del D299 vuole su tcgcharts lo stesso nome e lo stesso illustratore e poi la stessa illustrazione: si perde con "☆", "Star", "δ", con i nomi degli illustratori scritti in modo diverso e con le carte vintage, la cui illustrazione giapponese sta in un riquadro diverso. Intanto molte gemelle sono già fra le 2.550 stampe giapponesi del catalogo e della coda (es. Rayquaza VMAX di Evolving Skies e Blue Sky Stream 83, entrambe sul sito, non collegate).

**Regola.** Per ogni carta inglese senza gemella: candidate = le stampe giapponesi del catalogo e della coda non ancora collegate, con lo stesso nome dopo una normalizzazione scritta qui (minuscole; tolti "(giapponese)", "(Unlimited)", "(1st Edition)", "Pokémon"; "☆", "Star", "Gold Star" = star; "δ", "Delta Species" = delta; "&" = and; GX, EX, V, VMAX, VSTAR, LV.X, Prime, Legend, BREAK attaccati o staccati uguali). Decide l'illustrazione, come il D152 e il D301: soglia di sempre, 80/256. Due varianti, registrate ora:
- **M0**: la distanza di sempre (`print_match.art_distance`, riquadro fisso).
- **M1**: la distanza minima fra il riquadro inglese e il riquadro giapponese spostato (±4% in orizzontale e in verticale, a passi del 2%) e ingrandito o ridotto (90%, 100%, 110%), per le carte con impaginazione diversa.
Una stampa giapponese va a una sola carta inglese, quella con la distanza minore (D179); una carta inglese può avere più stampe giapponesi. Immagini: le nostre per il catalogo, TCGdex quando c'è l'id, altrimenti l'immagine di tcgcharts (permesso di Marek, D298), una richiesta ogni 3 secondi.

**Criteri.** G1 sui 213 collegamenti già sul sito: la variante dice "stessa illustrazione" per almeno il 95%. G2 sulle coppie con lo stesso nome ma non gemelle note (stampe giapponesi dello stesso nome delle carte inglesi già collegate, diverse dalla loro gemella): "stessa illustrazione" al massimo nel 5% (le ristampe con lo stesso disegno esistono, quindi una soglia, non zero). *Precisazione del 16 novembre, durante il download delle immagini e prima di ogni risultato:* per non chiedere a tcgcharts circa 900 immagini in più, G2 si misura sulle coppie le cui immagini sono già a disposizione (catalogo o scaricate per le coppie nuove). G3: dei collegamenti nuovi, 40 a caso guardati a occhio affiancati: almeno 38 giusti. Si adotta M0 se passa tutto, altrimenti M1 se passa tutto; altrimenti nessuna.

**Esito §67, primo giro (16 novembre 2026): nessuna variante adottata.** 4.389 coppie nuove (253 senza immagine), 219 gemelle note, 1.436 coppie stesso nome non gemelle. M0: G1 95,9% sì; G2 7,9% no (soglia 5%); 297 collegamenti nuovi su 277 carte inglesi; G3 letto a occhio sui 40 a caso di M0: 36 giusti, no (soglia 38). M1: G1 96,4% sì; G2 8,2% no; 336 collegamenti. Gli sbagli di G3 hanno una causa sola: ristampe giapponesi con la stessa illustrazione in un'altra epoca, prese al posto della stampa d'origine (Charmander e Zapdos del Base Set inglese legati all'Expansion Pack 20th Anniversary del 2016; Reshiram di Black & White legato a una promo del 25° anniversario), più un Mewtwo che non è la stessa carta. Anche le coppie di G2 "uguali" guardate a campione sono soprattutto ristampe dello stesso disegno.

## 67b. Gemelle della stessa era (registrato il 16 novembre 2026, dopo l'esito del §67 e prima di questo giro; D307)

**Regola.** Come il §67 (M0 e M1, stessa soglia, stesse immagini), con un vincolo in più: la stampa giapponese deve stare nella stessa era del sito della carta inglese (`series_of`, le sei ere del D255, che le giapponesi già seguono). Una ristampa di un'altra epoca non è la gemella. **Criteri invariati** (G1 ≥ 95%, G2 ≤ 5%, G3 ≥ 38 su 40), sulle coppie che passano il vincolo; G3 su 40 collegamenti nuovi presi a caso **fra quelli non già guardati** nel primo giro. Si adotta M0 se passa tutto, poi M1. Se nessuna passa non si fa un terzo giro su questi dati.

**Esito §67b (16 novembre 2026): G2 non superato, nessuna variante adottata per regola.** M0: G1 95,9% sì; G2 19,3% no (544 coppie); G3 sì, 40 su 40 giuste sui 40 nuovi presi fra i non già guardati (fra cui i vintage che il §67 sbagliava: Mewtwo, Nidoking e Machamp del Base Set legati all'Expansion Pack giapponese del 1996); 273 collegamenti nuovi su 261 carte inglesi. M1: G1 96,4%, G2 19,7%, 299 collegamenti. Causa del G2, guardata coppia per coppia: delle 61 coppie "non gemelle" con distanza fino a 30, 49 sono la **stessa stampa giapponese registrata con due id** (quello di TCGdex e quello di tcgcharts: ja:sv8a-217 e ja:terastal-festival-ex-217, ja:sm10b-060 e ja:sky-legend-60…), e 15 di queste coppie sono entrambe pubblicate sul sito come carte diverse; le altre sono stampe giapponesi diverse con lo stesso disegno nella stessa era. G2 misura quindi i doppioni del catalogo, non gli errori del confronto. Per regola non si fa un terzo giro su questi dati; l'adozione resta al proprietario (eccezione del P12, D250). Risultati in `results/ja_twins/`.

## 68. Storico nuovo senza ricostruire (registrato il 17 novembre 2026, prima del codice e dei risultati; D322)

**Domanda (Oscar).** Ogni storico lungo nuovo chiede una ricostruzione completa di 2,5 ore: serve un motore che non la chieda.

**Variante H.** Quando alcune carte già nel catalogo ricevono vendite vecchie (uno storico lungo), il motore riparte dall'ultimo stato salvato come nel §60: quelle carte ripartono vuote e si ricalcolano con tutte le loro vendite seguendo i fattori d'era e i parametri condivisi fermi (non li muovono); le altre carte restano come nello stato salvato; i livelli degli indici delle settimane già calcolate non cambiano, le settimane dopo si calcolano con i valori nuovi. L'elenco delle carte con storico nuovo lo scrive l'unione degli storici.

**Prova.** Due gruppi di carte vere: G1 = le 66 carte dello storico del 17 novembre (seconda parte); G2 = 30 carte estratte a caso (seme 68) tra quelle con vendite di almeno 2 anni. Per ogni gruppo: A = ricostruzione completa senza le vendite del gruppo più vecchie di 13 settimane dall'ultima vendita del file (salva gli stati); B = H partendo dagli stati di A con tutte le vendite; C = ricostruzione completa con tutte le vendite (una sola, comune ai due gruppi).

| # | Criterio | Soglia |
|---|---|---|
| H1 | carte fuori dal gruppo | valori di B identici a quelli di A |
| H2 | carte del gruppo, valore rispetto a C | mediana dello scarto assoluto ≤ 2%, 95° percentile ≤ 10% |
| H3 | carte del gruppo, SlabRange | copertura delle loro vendite delle ultime 13 settimane in B non più bassa di quella di C meno 2 punti |
| H4 | indici d'era, Giappone e SlabDex | variazione settimanale delle ultime 13 settimane: mediana della differenza assoluta tra B e C ≤ 0,5 punti percentuali |
| H5 | tempo | B sotto i 15 minuti |

Si adotta se H1–H5 passano su tutti e due i gruppi (P12, D310: il giro dopo, sul prossimo storico vero, è la verifica). La ricostruzione completa resta il 1° del mese ed è lei il campione.

**Esito §68 (17 novembre 2026): non passa, non si adotta.** Risultati in `results/rehist/G1.result.json` e `G2.result.json`.

| # | G1 (66 carte) | G2 (32 carte) |
|---|---|---|
| H1 altre carte identiche ad A | no: 4.326 voci diverse (valori fino all'1,7%, 99° percentile 1,4%) | no: 5.005 voci diverse (99° percentile 0,8%, una fino al 44%) |
| H2 gruppo contro C | sì: mediana 0,8%, 95° percentile 2,5% | no: mediana 0,3%, 95° percentile 20,8% |
| H3 SlabRange | sì: 76,8% contro 76,4% | sì: 73,2% contro 73,9% |
| H4 indici | sì: 0,07 punti | sì: 0,13 punti |
| H5 tempo di B | no: 25 minuti | no: 19 minuti |

Perché: (H1) le altre carte non possono restare identiche: nelle ultime settimane di A le carte del gruppo erano carte normali e muovevano i fattori d'era e le forchette dell'era × fascia, in B ripartono come satelliti; (H2, G2) gli scarti grandi sono quasi tutti delle stampe 1st Edition e Shadowless della carta base del gruppo (Blastoise base1-2/1st PSA 10: 238.969 $ in B contro 107.289 $ in C) e di carte con 1 vendita in 90 giorni: nella ripresa ogni carta si rifaceva tutta da sola in ordine di id, e una 1st Edition partiva dal valore della carta base non ancora rifatta; (H5) ogni corsa ha 15–20 minuti fissi (2,4 milioni di vendite da leggere, SlabRange, pagina): la soglia di 15 minuti era più bassa del costo di una corsa qualsiasi, anche senza storico (l'aggiornamento giornaliero del 17 novembre: 35 minuti in tutto). Il guadagno vero contro la ricostruzione completa (C: 85 minuti; A: 107–160) è di 4–6 volte.

## 68b. Storico nuovo senza ricostruire, secondo giro (registrato il 17 novembre 2026, dopo l'esito del §68 e prima di questo giro; D322)

**Correzione.** La ripresa rifà le carte settimana per settimana tutte insieme, le carte base prima delle loro stampe (come la ricostruzione completa); le stampe 1st Edition e Shadowless di una carta con storico nuovo ripartono anche loro. Nel codice: `SLABWISE_REPLAY_WEEKLY=1`, spento sul sito.

**Gruppi.** G2 (lo stesso del §68, per vedere la correzione) e G3 = 30 carte nuove estratte a caso (seme 681) tra quelle con vendite di almeno 2 anni, fuori da G1 e G2. Stessi bracci A, B, C.

| # | Criterio | Soglia |
|---|---|---|
| H1b | carte fuori dal gruppo, valore in B contro A | 99° percentile dello scarto assoluto ≤ 2% |
| H2 | carte del gruppo, valore contro C | mediana ≤ 2%, 95° percentile ≤ 10% (invariato) |
| H3 | SlabRange del gruppo | come nel §68 (invariato) |
| H4 | indici, variazione settimanale delle ultime 13 settimane | come nel §68 (invariato) |
| H5b | tempo | B non più di un terzo di C |

**Detto apertamente:** H1b e H5b sostituiscono H1 e H5 **dopo** aver visto l'esito del §68 (sopra il perché: H1 era impossibile per costruzione, H5 sotto il costo fisso di ogni corsa). Per questo, anche se il §68b passa, la variante H entra sul sito solo con il sì di Oscar; H2, H3 e H4 restano quelli registrati prima.

**Esito §68b (17 novembre 2026, sera): passa su tutti e due i gruppi; adottato il 18 novembre con il sì di Oscar ("Ok per tutto", D326).** Risultati in `results/rehist/G2.b.result.json` e `G3.b.result.json`.

| # | G2 (34 carte) | G3 (33 carte) |
|---|---|---|
| H1b altre carte, 99° percentile | 0,41% (massimo 1,1%) | 0,29% (massimo 2,5%) |
| H2 gruppo contro C | mediana 0,17%, 95° percentile 5,2% | mediana 0,15%, 95° percentile 1,6% |
| H3 SlabRange | 72,2% contro 72,7% | 69,6% contro 69,9% |
| H4 indici | 0,11 punti | 0,18 punti |
| H5b tempo | 12 minuti contro 120 | 20 minuti contro 120 |

La correzione (ripresa settimana per settimana, carte base prima delle stampe) toglie gli scarti del §68 su G2 (95° percentile da 20,8% a 5,2%). Il primo storico vero dopo l'adozione è la verifica (D310).

## 69. Indice generale di tutte le lingue (registrato il 21 novembre 2026, prima del codice e dei risultati; D339)

**Domanda.** Oscar: "il generale diventa generale vero e allo stesso modo di quello giapponese ne avremo uno inglese e uno cinese, se ha senso con queste poche carte". Oggi lo SlabDex (indice generale, D169, D250) prende solo carte inglesi: 60 voci, 12 posti per era. Le stampe giapponesi e cinesi possono entrare nei posti della loro era senza rompere l'indice?

**Bracci.** A: il generale di oggi (solo inglesi). **Q**: lo stesso metodo (60 voci, 12 posti per era, le più scambiate) con le stampe giapponesi e cinesi nei posti della loro era (l'era viene dal set, D211, D338); le promo restano fuori come oggi. M: la media semplice degli indici d'era inglesi, come nel §51. Codice: `SLABWISE_IX_GLOBAL_TEST=1` in `prototype/build_real_data.py`, serie in `results/ix_global/series.json`, giudizio con `scripts/ix_quota_test.py` (lo stesso del §51, SEATS=12, Q3 contro A).

**Criteri (gli stessi del §51, fissati ora).** Q1: a ogni ribilanciamento ogni era con almeno 12 voci idonee ha almeno 12 posti. Q2: scarto mediano a 13 settimane tra Q e M non peggiore di quello di A. Q3: volatilità di Q (variazioni settimanali logaritmiche, ultime 26 settimane, ×√52) ≤ 1,5 × quella di A. Q4: nessuna variazione settimanale di Q oltre ±15%. Solo riportato: quota di voci giapponesi e cinesi nei panieri di Q.

**Se passa.** Lo SlabDex diventa Q (tutte le lingue) dalla settimana di adozione; la serie di prima resta com'era (indici sigillati, D265) e si concatena. L'indice di oggi resta pubblicato come "SlabDex inglese". **Se non passa**: lo SlabDex resta inglese e si guarda con Oscar quale criterio cade.

**Indice Cina.** Si pubblica solo con almeno 10 stampe cinesi con prezzo nel suo paniere; sotto resta calcolato ma nascosto. Soglia fissata ora, prima di avere le cinesi nel catalogo.

## 70. Il formato dei negozi giapponesi come segno di giapponese (registrato il 22 novembre 2026, prima della misura sulle carte del sito)

**Domanda.** Oscar: "la ragione delle poche vendite?… proviamo i nomi". Su 64 stampe giapponesi in coda con almeno 10 vendite e meno del 60% riconosciute, la causa più grande è "nessun segno di giapponese" su titoli come `Mewtwo VSTAR SAR[s12a 221/172](High Class Pack "VSTAR Universe")`: il formato dei negozi giapponesi e delle pagine inglesi di SNKRDUNK, che vendono solo carte giapponesi, senza la parola "japanese".

**Regola provata** (`SLABWISE_JA_FORMAT=1`, `_JA_STORE` in `slabwise/sources/auction_titles.py`): per una stampa giapponese vale come segno di giapponese il codice di set giapponese con numero/totale tra quadre (`[s12a 221/172]`, `[SV-P 192]`, `[e1 102/128]`) o la linea di prodotto giapponese tra tonde (`(Expansion Pack "…")`, `(High Class Pack …)`, `(… Promotional cards)`). Tutte le altre condizioni (numero, stampa, esclusioni) restano.

**Già visto prima di registrare (detto apertamente).** Sui 64 in coda le vendite riconosciute passano da 1.280 a 2.639; 40 titoli nuovi presi a caso e guardati a occhio, tutti della carta giusta.

**Criterio (fissato ora).** P1: sulle stampe giapponesi già sul sito, 60 titoli che la regola aggiunge, presi a caso, guardati a occhio: almeno il 95% della carta giusta (stesso Pokémon, numero e stampa). Solo riportati: vendite in più per le giapponesi del sito, e come cambiano le stime alla prima ricostruzione. **Se passa** la regola si accende; **se no** resta spenta e si guarda dove sbaglia.

**Risultato (22 novembre 2026).** Sulle 217.303 vendite tcgcharts delle stampe giapponesi del sito la regola ne aggiunge **48.652** (da 117.607 a 166.259 riconosciute, +41%). P1: dei 60 titoli nuovi presi a caso (seme 7070) 59 sono della carta giusta; il sessantesimo (`Bulbasaur : Old Back [PMCG1-2] … Resale`) è dubbio e lo conto sbagliato: **98,3% ≥ 95%, passa**. La regola si accende (D342). Le stime nuove si riportano alla prima ricostruzione.

## §71 (registrato il 28 novembre 2026, prima della misura). Titoli di altri prodotti: "Ancient Mew" e i libretti

**Perché.** Il 28/11 la caduta di Mewtwo di Base Set 2 PSA 10 (Slabprice da 7.473 a 2.069 €) veniva da vendite assegnate dalla fonte che erano l'Ancient Mew promo del film ("PSA 10 ANCIENT MEW | Game Movie Pokemon 2000") e un libretto JR East. La regola generale sul nome (§63, §63b) non ha passato N1 e resta spenta; questa è più stretta.

**Già visto prima di registrare (detto apertamente).** Le 3 vendite del Mewtwo qui sopra; nessun'altra misura.

**Regola.** Per le carte inglesi, un titolo con "ancient mew", "booklet" o "insert" (parola intera) è escluso come gli altri prodotti dell'elenco EXCLUDE. Nel catalogo non c'è nessuna carta Ancient Mew.

**Criteri.** Q1: delle vendite tolte (tutte se sono al massimo 60, altrimenti 60 a caso), lette a mano, almeno il 95% non è della carta a cui erano assegnate. Q2: nessuna carta del sito perde più del 20% delle sue vendite PSA dell'ultimo anno.

**Esito §71 (28 novembre 2026): superato.** Sullo storico e sulle vendite recenti delle carte inglesi la regola toglie 146 vendite. Q1: 60 prese a caso e lette: 57 non sono della carta a cui erano assegnate (Ancient Mew promo del film finito sui Mew e Mewtwo promo e sul Mewtwo di Base Set 2, l'inserto "Catch Mew!"), 3 sì: tre promo vendute con il loro inserto (Snorlax svp-051 "ETB Insert", Pikachu Van Gogh svp-085 "With Insert Card", Charizard V SWSH050 "Holo Insert"); 57/60 = 95%, la soglia. Q2: la carta che perde di più è Mewtwo di Base Set 2 con il 7,2% delle vendite PSA dell'anno (6 su 83). Le tre promo con inserto restano un difetto noto: una regola che tolga "insert" solo quando non è la promo stessa va registrata a parte.

## §72 (registrato il 30 novembre 2026, prima della misura). Allerta prezzo (D349)

Non cambia i valori: decide quali voti mostrano l'avviso. Criteri come in D349, fissati qui prima di contare le carte: valore della settimana, o una vendita, oltre 3 volte o sotto un terzo del valore di 8 settimane prima; al massimo 5 vendite sopra il livello vecchio, oppure più della metà del salto su case d'asta; spenta dopo 8 settimane con almeno 5 vendite e meno del 30% di variazione; "corsa rientrata" sotto la metà del picco, per 8 settimane.

- **A1 (precisione).** 30 voti in allerta presi a caso e letti a mano (vendite, sedi, titoli): almeno 24 su 30 devono essere movimenti che un collezionista chiamerebbe anomali (corsa su poche vendite, vendite strane, crollo su poche vendite).
- **A2 (misura).** Voti in allerta al massimo il 5% dei voti pubblicati: oltre, l'avviso non distingue più.
- **A3 (casi noti).** L'allerta si accende sui voti PSA 10 di Team Aqua's Kyogre EX (dc1-6), Team Magma's Groudon EX (dc1-15), Charizard G LV.X (dpp-DP45) e Charizard Base Set (base1-4) con i dati del 30 novembre.

Se A1 o A2 non passano, le soglie non si toccano dopo aver visto i risultati: si registra un §72b.

### §72, esito della prima misura (1° dicembre 2026, dati del sito del 30 novembre)

- **A2 non passa**: 1.586 voti in allerta su 12.776 pubblicati (12,4%, soglia 5%), su 1.014 carte; 1.448 accese, 138 "corsa rientrata".
- **A3**: accesa su dc1-6 (rientrata), dc1-15, dpp-DP45 e base1-4. Su base1-4 la accende una vendita sola a 156 $, non il valore.
- Diagnosi: 850 allerte su 1.586 nascono da una vendita isolata fuori banda mentre il valore della settimana non si è mai mosso di 3 volte; quelle vendite le pesa già il modello (§61) e le revisioni del D350. 377 allerte sono su voti sotto i 100 $.
- A1 non misurato: con A2 fallito le soglie non si toccano; si registra il §72b.

## §72b (registrato il 1° dicembre 2026, prima della nuova misura). Allerta prezzo solo sul valore

Cambia due cose del §72; il resto (8 settimane, 5 vendite, metà d'asta, spegnimento, corsa rientrata) resta uguale.
1. Accende l'allerta solo il **valore della settimana** oltre 3 volte o sotto un terzo del valore di 8 settimane prima, non una vendita sola: una vendita isolata è compito delle vendite sospette (D350) e del bollettino (H2–H4).
2. Solo voti che, al picco o al valore di partenza, valgono almeno **100 $**: sotto, un salto di 3 volte è di poche decine di dollari e non è il movimento che un creator mostrerebbe.

Misure come nel §72: **A1** almeno 24 su 30 a caso; **A2** al massimo il 5% dei voti pubblicati; **A3** accesa su dc1-6, dc1-15 e dpp-DP45 (il Charizard Base Set esce dal caso noto: il suo valore non si è mosso, le vendite basse sono state escluse a mano il 30/11, D350). Se A1 o A2 non passano, l'allerta non va sul sito e si torna da Oscar.

### §72b, esito (1° dicembre 2026, dati del sito del 30 novembre; codice `slabwise/alert.py`, non collegato al sito)

- **A2 passa**: 587 voti su 12.776 (4,6%), su 391 carte; 495 accese, 92 rientrate.
- **A3 passa**: accesa su dc1-15 e dpp-DP45, "rientrata" su dc1-6.
- **A1 non passa: 21 su 30** (soglia 24). I 9 casi che un collezionista non chiamerebbe anomali: 8 sono stampe giapponesi; 6 hanno 0 o 1 vendita oltre il livello vecchio (il valore si è mosso trascinato dagli altri voti o dalla gemella, non da vendite); 4 sono corse partite fra giugno e agosto, su carte che non arrivano mai a 5 vendite in 8 settimane e quindi non si spengono; in altri il valore di partenza è una settimana isolata molto più bassa delle vicine. Campione con seme 72, letto a mano il 1° dicembre.
- Come da §72b l'allerta non va sul sito; si torna da Oscar.

## §72c (registrato il 1° dicembre 2026, prima della nuova misura; Oscar: "Va bene per l'allerta"). Solo corse recenti, con vendite

Sul §72b cambiano tre cose:
1. L'allerta si accende solo se la corsa è **partita nelle ultime 8 settimane**.
2. Si spegne comunque **8 settimane dopo** l'ultima settimana che l'ha accesa, anche senza 5 vendite; la "corsa rientrata" resta come nel §72.
3. Serve **almeno una vendita vera** (non scartata dal modello) oltre il livello di 8 settimane prima: un valore che si muove senza vendite è un problema del motore e va nel bollettino, non nell'allerta.

Misure e soglie del §72b invariate: A1 almeno 24 su 30 a caso (seme 72), A2 al massimo il 5%, A3 accesa su dc1-6, dc1-15 e dpp-DP45 (accesa o rientrata). Se non passa, l'allerta non va sul sito.

### §72c, esito (1° dicembre 2026, dati del sito del 30 novembre)

- **A2 passa**: 324 voti su 12.776 (2,5%), 267 carte; 271 accese, 53 rientrate.
- **A1 passa**: 28 su 30 letti a mano (seme 72); fuori: Raichu Classic PSA 10 (valore di partenza vecchio e alto, vendite regolari) e Mewtwo Melee PSA 10 (partenza da una settimana isolata bassa).
- **A3 non passa**: accesa su dc1-15 e dpp-DP45, spenta su dc1-6. Le cinque vendite alte del Kyogre (fra 192.000 e 384.000 $) il modello le ha tutte messe da parte (attendibilità 0) e il valore è tornato a 4.125 $: per la regola 3 non c'è nessuna vendita creduta oltre il livello vecchio.
- Come registrato, l'allerta non va sul sito; decide Oscar.

## §73 (registrato il 30 novembre 2026, prima della misura). Vendite sospette: titoli, isolate, ordine dei voti (D350)

**A. Titoli che dicono un'altra carta o un altro voto.** Una vendita PSA di una carta del catalogo si esclude quando il titolo contiene: un voto PSA scritto diverso da quello assegnato (`PSA 9` su una vendita PSA 10, e così per ogni voto); `japanese`, `japan`, `jpn` o `jp` su una carta inglese; `celebrations` su una carta che non è di Celebrations; `lot`, `bundle`, `x2`…`x9` o `N cards`; il nome di un altro ente (CGC, BGS, Beckett, TAG, ACE) seguito da un voto, oltre a quanto già toglie il §66.
- **A1.** 60 vendite escluse prese a caso e lette: almeno 57 non sono della carta o del voto a cui erano assegnate (95%, come §71).
- **A2.** Nessuna carta perde più del 10% delle sue vendite PSA dell'ultimo anno; oltre, quella carta si guarda a mano prima di adottare.

**B. Sospette isolate.** Una sospetta (§61) è isolata se non ha, nella stessa carta, voto e direzione (sopra o sotto), un'altra sospetta entro 28 giorni con prezzo tra la metà e il doppio. Le isolate escono dalla revisione e restano al modello.
- **B1.** Tra le sospette misurate dal motore nella ricostruzione (fino a 150), almeno il 95% delle isolate ha probabilità di essere genuina sotto 0,2.

**D. Ordine dei voti e vendite ripetute.** (1) Il valore di un voto che scende sotto il 70% del valore del voto PSA subito più basso della stessa carta non si pubblica: resta quello della settimana prima, con "da verificare". (2) Vendite della stessa carta e voto con lo stesso titolo e lo stesso prezzo entro 7 giorni contano come una sola.
- **D1.** Sui casi noti: con i dati del 30 novembre (prima dell'esclusione a mano) il PSA 10 del Charizard Base Set (base1-4) non scende sotto il PSA 9.
- **D2.** Errore mediano sulla vendita successiva (metrica del protocollo) non peggiore di oltre 1% in nessuna fascia di liquidità rispetto al motore attuale (P12).
- **D3.** Voti fermati da (1) al massimo il 2% dei voti pubblicati.

**Revisione.** Ogni lunedì una issue nuova nel repository privato con le 10 sospette dei gruppi C e D che spostano di più un valore di oggi, con il link all'annuncio. Le decisioni vanno nel registro delle eccezioni (D275).

Le soglie non si cambiano dopo aver visto i risultati: se un criterio non passa si registra un §73b.

## §74 (registrato il 1° dicembre 2026, prima della misura). Mercari, Yahoo! Auctions, PokeColor e SNKRDUNK sulle inglesi (D353)

Le vendite di queste piattaforme lette da tcgcharts entrano con i controlli del D302 (voto PSA 7–10, set e numero del titolo uguali alla carta, nessun altro ente nel titolo), i prezzi già in dollari della fonte, e una sola copia della stessa vendita.
- **M1 (identità).** 60 vendite prese a caso tra quelle che entrano, 15 per piattaforma (o tutte se sono meno), lette a mano: almeno 57 su 60 della carta e del voto giusti.
- **M2 (livello).** Per ogni piattaforma, la mediana del rapporto tra il prezzo della vendita e il valore della stessa carta e voto calcolato senza quella piattaforma sta tra 0,6 e 1,4; fuori, la piattaforma resta fuori e si registra un §74b.
- **M3 (backtest).** Errore mediano sulla vendita successiva non peggiore di oltre 1% in nessuna fascia di liquidità, per le stampe giapponesi e per le inglesi (P12).

Le soglie non si cambiano dopo aver visto i risultati.

**Esito parziale §74 (1° dicembre 2026, codice dietro `SLABWISE_TC_MORE=1`, spento).** Vendite che passano i controlli sulle carte del catalogo: Mercari 3.587 su 4.434, Yahoo! Auctions 769 su 913, PokeColor 1.056 su 1.096 (+ HK 35 su 35), SNKRDUNK sulle inglesi 108 su 111.
- **M1: passato, 60 su 60.** Campione con seme 74, 15 per piattaforma, letto a mano: tutte della carta e del voto giusti (`/home/claude/work/m1.json` nella sessione).
- **M2: passato in prima stima.** Mediana del rapporto tra prezzo e valore pubblicato della stessa carta e voto alla data (valori del sito che non contengono queste piattaforme): Mercari 0,90, Yahoo! Auctions 0,88, PokeColor 0,80, PokeColor HK 0,77, SNKRDUNK inglesi 0,98; tutte tra 0,6 e 1,4.
- **M3: da fare** con il backtest su GitHub.

## §75 (registrato il 2 dicembre 2026, prima della misura). Vendite confermate (D355)

Ricostruzione con le vendite confermate di Kyogre (dc1-6) e Groudon (dc1-15) PSA 10 contro la stessa ricostruzione senza.
- **C1** Kyogre e Groudon PSA 10: il valore dell'ultima settimana sta fra la più bassa e la più alta delle loro vendite confermate degli ultimi 6 mesi.
- **C2** Groudon PSA 10: nelle ultime 8 settimane nessuna settimana si muove di oltre 2 volte rispetto alla precedente (oggi 38.000 → 145.000).
- **C3** Le carte senza vendite confermate: almeno il 99% dei voti cambia di meno dell'1% (il registro tocca solo le sue carte; si muovono appena i fattori di era).
- **C4** Errore di previsione del protocollo (§10) sulle vendite delle 4 settimane dopo il taglio, intero catalogo: non peggiora di oltre lo 0,5% relativo.
Se una non passa, le vendite confermate non vanno sul sito e si torna da Oscar.
Come si misura (scritto prima della misura, 2/12): la ricostruzione completa supera i 350 minuti (D352), quindi C1 e C2 si misurano a ogni ricostruzione normale rifacendo le due carte sullo stato salvato, con i fattori d'era fermi, settimana per settimana nelle ultime 8 settimane con le sole vendite note a quella data (`SLABWISE_CONFIRMED_TEST`, `results/confirmed_test.json`). Con i fattori fermi le altre carte non si muovono: C3 e C4 si misurano alla prima ricostruzione completa con il registro acceso (`SLABWISE_CONFIRMED=1`).

### §75, esito (2 dicembre 2026, build 46836400113, valori PSA 10 delle ultime 8 settimane)

| Carta | Senza le confermate | Con le confermate | Vendite confermate |
|---|---|---|---|
| Groudon dc1-15 | 51.715 → 100.968 → 143.920 → 79.035 | 219.899 → 155.847 → 169.888 → 147.184 | 92.618 – 204.000 |
| Kyogre dc1-6 | 5.027 → 4.037 | 398.149 → 315.042 | 192.000 – 384.000 |

- **C1 passa**: Groudon 147.184 e Kyogre 315.042, tutti e due dentro le loro vendite confermate.
- **C2 passa**: con le confermate il Groudon non si muove mai di oltre 2 volte da una settimana all'altra (al massimo −29%); senza, saliva di 1,7 volte in una settimana.
- C3 e C4 alla prima ricostruzione completa, come registrato. Il registro si accende sul sito (`SLABWISE_CONFIRMED=1`): le carte con vendite confermate si ricalcolano dall'inizio con il ripasso del §68b, a fattori d'era fermi.

## §76 (registrato il 2 dicembre 2026, prima della misura). Rischio di corsa: prevedere chi corre (D355, scheda 2026-12-rischio-corse)

Il modello si stima solo su dati fino al 30 giugno 2026 e si giudica sulle corse dal 1° luglio al 30 novembre 2026. Corsa = una vendita d'asta oltre 5 volte il valore di 8 settimane prima, oppure un valore settimanale oltre 3 volte quello di 8 settimane prima (§72c).
- **R1** Fra il 5% dei voti con il rischio più alto ci sono almeno il 40% delle corse (oggi, a caso, sarebbe il 5%).
- **R2** Area sotto la curva ROC almeno 0,80.
- **R3** Nessuna informazione dopo il 30 giugno entra nelle variabili.
Se passa, il rischio entra nel bollettino come controllo H10 e nella lista delle vendite da controllare; non cambia nessun valore.

## §77 (registrato il 2 dicembre 2026, prima della misura). La regola delle varianti sui titoli (D337)

Oscar, 2/12: "inizia subito a scrivere la regola che è la roba che ci sta bloccando di più". Le varianti del perimetro (292 carte, il 61% della capitalizzazione che manca) non possono entrare finché le loro vendite finiscono sulla carta base (D337). Oggi la carta base scarta solo i titoli con "1st Edition" o "Shadowless".

**La regola.**
- **V-a.** Sulla carta base, inglese o giapponese, un titolo che nomina un'altra stampa esce come "stampa diversa": "reverse holo/foil", "rev holo", "no rarity", "no symbol", "master ball" (e le scritte giapponesi マークなし, マスターボール). Le carte variante richiedono già la loro parola (D337).
- **V-b.** Un set giapponese conta come "solo 1st Edition" (D282) se, sulle sue carte, almeno l'80% delle vendite PSA del 2024–2026 ha "1st Edition", "1ED" o "初版" nel titolo e il rapporto fra la mediana dei prezzi con e senza la scritta, voto per voto, sta fra 0,8 e 1,25 (almeno 30 vendite per parte, o la prima condizione al 95%). Lì la scritta non è un'altra stampa e la vendita resta sulla carta. Negli altri set giapponesi la scritta porta fuori dalla carta base (come oggi).

**Misure** (archivio delle vendite 2024–2026, titoli come assegnati dalla fonte):
- **V1** Su 60 vendite tolte dalla carta base dalla V-a, prese a caso (seme 77), almeno 57 sono davvero un'altra stampa, letto a mano.
- **V2** Su 30 vendite tenute sulla carta base di un set marcato "solo 1st Edition" dalla V-b, almeno 28 sono la stampa giusta.
- **V3** Quante vendite cambiano posto, per lingua e per regola, e su quante carte del sito; nessuna soglia, si riporta.
Se V1 o V2 non passano la regola non si accende e si torna da Oscar. Se passano, si accende (P12) e le varianti V-a si aggiungono alla mappa (`scripts/tc_variants.py`).

### §77, esito (2 dicembre 2026, archivio tcgcharts 2024–2026)

- **V3**: la V-a toglierebbe 4.025 vendite dalla carta base (2.279 giapponesi, 1.746 inglesi) su 270 carte. La V-b marca "solo 1st Edition" due set: Pokekyun Collection (83% dei titoli con "1st", rapporto 0,85) e Dark Rush (82%, 0,84).
- **V2 passa**: 30 su 30 delle vendite tenute sono la carta giusta (29 Pokekyun, 1 Dark Rush).
- **V1 non passa: al massimo 35 su 60** (letti a mano, seme 77). Le 25 sbagliate sono quasi tutte carte che **esistono solo** in versione reverse, quindi la parola non indica un'altra stampa:
  - le promo Neo Premium File 2 (Pichu, Entei, Charizard);
  - le promo Yu Nagaba delle eeveeluzioni;
  - la promo Kanazawa di Sobble e il Pikachu di Hiroshima;
  - il nome stesso della carta, "Reverse World's Giratina".

  Giuste invece: le Jungle "No Symbol", le Reverse di Call of Legends ed Evolutions, le Master Ball e le "No Rarity" finite su carte giapponesi sbagliate.
- Come registrato, la regola non si accende; si torna da Oscar.

## §77b (registrato il 2 dicembre 2026, prima della misura; Oscar: "va bene certo"). La regola delle varianti, ristretta

Cambia solo la V-a del §77; la V-b (set giapponesi solo 1st Edition) e le misure restano uguali (V1 almeno 57 su 60 a caso con seme 77, V2 già passata, V3 riportata).
- **Reverse**: "reverse holo/foil", "rev holo/foil" toglie la vendita dalla carta base solo nei set dove una Reverse Foil è nel perimetro: Legendary Collection (base6), Expedition, Aquapolis, Skyridge (ecard1–3), FireRed & LeafGreen, Team Rocket Returns, Deoxys, Emerald, Unseen Forces, Delta Species, Legend Maker, Holon Phantoms, Crystal Guardians, Dragon Frontiers, Power Keepers (ex6–ex16), Supreme Victors (pl3), Call of Legends (col1), Evolutions (xy12). Mai quando la parola fa parte del nome ("Reverse World"). Nelle promo e negli altri set la parola resta com'è: lì le carte esistono solo così.
- **No Rarity / No Symbol / Master Ball**: come nel §77, su tutte le carte base: queste stampe esistono solo in set precisi (Expansion Pack giapponese, Jungle senza simbolo, Master Ball del 151 e di pochi altri), e sulle altre carte la parola vuol dire che la vendita è di un'altra carta.

### §77b, esito (2 dicembre 2026)

- **V3**: 1.716 vendite tolte (1.313 inglesi, 403 giapponesi) su 136 carte.
- **V1 non passa: 55 su 60.** Le 5 sbagliate: "Reverse Holo" scritto per sbaglio da chi vende su carte che una Reverse non l'hanno, cioè Flareon ex di Delta Species, Salamence ex di Deoxys e Flying Pikachu di Evolutions. I prezzi lo confermano: stesse mediane con e senza la parola (Flying Pikachu PSA 9: 27 contro 20 $; Salamence ex PSA 9: 375 contro 367 $). Dove la Reverse esiste davvero i prezzi si staccano: Mew di Legend Maker PSA 9 221 contro 2.200 $, Charizard di Crystal Guardians PSA 9 1.151 contro 18.000 $.
- Scelta sbagliata mia: la proposta approvata da Oscar diceva "solo alle carte che hanno davvero quella variante", e io l'ho registrata per set intero. La regola non si accende; segue il §77c, che fa quello che Oscar ha approvato.

## §77c (registrato il 2 dicembre 2026, prima della misura). Reverse solo sulle carte con la Reverse Foil nel perimetro

Come il §77b, ma la parola "reverse" toglie la vendita solo dalle 49 carte base che hanno una Reverse Foil con lo stesso nome e set fra le varianti del perimetro (`data/reverse_in_perimeter.json`; dove il nome nel set corrisponde a più carte, tutte). No Rarity, No Symbol e Master Ball come nel §77. Misure uguali: V1 almeno 57 su 60 (seme 77); V2 già passata.

### §77c, esito (2 dicembre 2026)

- **V1 passa: 60 su 60** (seme 77): Jungle senza simbolo, Expansion Pack giapponese senza simbolo di rarità, Master Ball del 151 finite su carte sbagliate, Reverse di Crystal Guardians, Legend Maker, Dragon Frontiers.
- **V3**: 1.530 vendite dell'archivio sulla carta sbagliata (1.127 inglesi, 403 giapponesi) su 105 carte.
- Accesa (P12). Nota trovata accendendola: per le carte inglesi "reverse" e "no symbol" erano già fuori per tutte (lista `EXCLUDE`), e "no rarity" per le giapponesi (`JA_EXCLUDE`). Cambia davvero la Master Ball, che prima restava sulla carta base, e la V-b: Pokekyun Collection e Dark Rush entrano fra i set "solo 1st Edition" e i loro titoli con "1st Edition" tornano sulle carte. Quello che bloccava le varianti non era il titolo ma la mappa: da oggi il giro dei candidati passa le varianti della classifica a `scripts/tc_variants.py` (Reverse Foil, No Rarity, Master Ball, 1st Edition giapponesi), come le 1st Edition e Shadowless del D320.


## §78 (registrato il 9 dicembre 2026, prima della misura). Tolleranza nei panieri degli indici (scheda 2026-12-segnalazioni-paniere)

Gira con le altre prove sugli indici quando il perimetro è coperto al 100% (D340, D365); fino ad allora nessun conto.

- **Campione**: paniere rifatto da zero a ogni ribilanciamento (METHOD §4b): le N voci più scambiate con almeno 6 vendite credibili in 13 settimane.
- **Variante T**: a ogni ribilanciamento una voce già nel paniere resta se ha ancora almeno 6 vendite credibili e la sua posizione per vendite nel gruppo è ≤ ⌈1,5 × N⌉; i posti rimasti vanno, in ordine, alle voci più scambiate fuori dal paniere. Per le quote (SlabDex, Giappone) la regola vale dentro ogni quota. Il resto non cambia: pari peso, concatenamento, revisione ogni 13 settimane.
- **Indici misurati**: sei ere, Giappone, SlabDex, indici per voto, indici per Pokémon, indici di set; tutta la serie ricostruita.
- **Criteri** (tutti devono passare):
  - T1, ricambio: la quota media di voci cambiate per ribilanciamento scende di almeno il 25% rispetto al campione, nella media degli indici d'era, Giappone e SlabDex;
  - T2, fedeltà: per ognuno di questi indici, correlazione delle variazioni settimanali con il campione ≥ 0,95 e differenza assoluta del rendimento a 52 settimane ≤ 5 punti;
  - T3, rappresentatività: a ogni ribilanciamento almeno l'80% delle voci del paniere T è fra le prime N del momento, in ogni indice d'era, Giappone e SlabDex;
  - T4, margine: il margine a 1 mese (`margin4`) mediano non sale di più del 10%.
- **Esito**: se tutto passa, T si adotta al primo giro (P12) e il giro successivo fa da verifica. Le soglie non si cambiano dopo aver visto i risultati.

## §79 (registrato l'11 dicembre 2026, prima della misura). Cert letto dai titoli delle vendite tcgcharts (D378, scheda 2026-12-arbitraggio)

- **Campione**: vendite costruite come per il sito (`build_sales.py`, storico lungo, mercati giapponesi), senza cert per le vendite lette da tcgcharts.
- **Variante T**: le stesse vendite con `SLABWISE_TITLE_CERT=1`: il cert si legge dal titolo quando c'è un solo numero di 8-9 cifre non attaccato ad altre cifre, barre, trattini o punti e che non è una data (`slabwise/chains.py`). Il cert entra nello strato d'identità (stesso cert entro 3 giorni allo stesso prezzo = doppione) e nel modello (termine di copia `q_k`).
- **Carte misurate**: quelle con almeno un cert visto due o più volte dopo lo strato d'identità di T, di cui almeno una vendita letta da tcgcharts. Le due versioni girano in avanti con il motore adottato sulle sole carte misurate.
- **Criteri** (sulle vendite del campione, confrontate con il valore fatto 2-6 settimane prima, h = 4 come al §21):
  - K1, errore: l'errore mediano assoluto (log) di T non supera quello del campione di oltre lo 0,5% relativo;
  - K2, intervallo: la copertura dell'intervallo all'80% di T sta fra il 75% e l'85%, oppure non è più lontana dall'80% di quella del campione.
- **Solo informativi**: quante vendite prendono un cert, doppioni trovati in più, copie rivendute, giorni e salto di prezzo fra due vendite, coppie di sedi.
- **Esito**: se K1 e K2 passano, `SLABWISE_TITLE_CERT=1` va nel Sito al primo giro (P12) e il giro successivo fa da verifica. Se uno non passa, il cert dal titolo resta spento e si torna da Oscar. Le soglie non si cambiano dopo aver visto i risultati. Workflow "Prova catene" (`scripts/chain_check.py`, `results/real/chains.json`).

### §79, nota dell'11 dicembre (prima di qualunque esito)
La prima corsa (48801950930) non ha misurato K1 e K2: lo script riconosceva le vendite tcgcharts solo dall'id `tc-`, mentre quelle eBay hanno l'id `ebay:` (0 carte misurate, 4 cert dal titolo su 3,03 milioni di vendite). Corretto lo script (`ebay:` e `tc-`); campione, varianti e soglie restano quelli registrati sopra. Si rilancia.

### §79, esito (11 dicembre 2026, corsa 48819552048)
- Vendite con un cert letto dal titolo: 18.335 su 3,03 milioni; doppioni in più trovati dallo strato d'identità: 90. Carte misurate: 714; coppie vendita × valore: 6.478.320.
- **K1 passa**: errore mediano 0,13335 con il cert dal titolo contro 0,13337 senza (differenza −0,0000160; intervallo del bootstrap −0,0000327 / −0,0000050).
- **K2 passa**: copertura dell'intervallo all'80% 84,3% (senza: 77,5%), dentro la fascia 75–85%. Da tenere d'occhio: lo spostamento è più grande di quanto ci si aspetterebbe da così poche vendite; viene probabilmente dalla calibrazione rifatta sui dati diversi (D228).
- Solo informativi: 6.393 copie vendute almeno due volte su 129.974 con il cert; 6.961 rivendite, 3.063 entro 60 giorni; 77 giorni mediani fra due vendite; prezzo +10% mediano.
- **Adottato** (P12): `SLABWISE_TITLE_CERT=1` nel Sito e nella Diagnosi dall'11 dicembre; il giro successivo fa da verifica.

### §73: esito (11 dicembre 2026, D379)
Misura sul motore del sito (workflow «Prova §73», 11/12; parti R e T complete, la parte "build" per D1 e D3 fermata al limite di 340 minuti).
- **A non superato.** Su 2.731 vendite escluse in più, 2.576 per "celebrations": la regola prende anche "30th Celebration" (il set del 2026) e "Celebration Fanfare". A1: dei 60 titoli del campione 56 sono della carta e del voto giusti (37 del 30th Celebration, gli altri Celebration Fanfare e 25th Anniversary giapponese); solo i 4 lotti sono esclusi a ragione → 4/60 contro 57/60. A2: 22 carte perdono più del 10% delle vendite (30th-c-029 il 92%). Le altre parti di A (voto diverso nel titolo, giapponese su una carta inglese) non escludono nulla in più: lo fanno già i filtri a monte.
- **D(2) non adottata, pur con D2 superato** (errore sulla vendita successiva: alta 1,003, media 0,999, bassa 0,991 rispetto al campione). Esclude 228.229 vendite (226 carte oltre il 10%): sono quasi tutte copie diverse vendute allo stesso prezzo con il titolo dell'etichetta PSA (venditori e caveau con più copie), cioè vendite vere. Toglierle non cambia l'errore ma toglie volume vero: contro il P8.
- **D1, D3 non misurati** (ricostruzione completa oltre il limite).
- Il §73 si chiude qui. Le cause dei voti fuori ordine si studiano caso per caso: la prima trovata (Latias ☆ `ex8-105`: le vendite PSA 10 a 8.401 e 15.000 $ e PSA 9 a 1.125 $ sono della promo dei Mondiali 2006, un'altra stampa) va in una prova nuova, registrata prima della misura.

## §80 (registrato il 12 dicembre 2026, prima del codice e della misura). Titoli di altre stampe e altri prodotti nelle vendite assegnate dalle fonti

**Perché.** I voti fuori scala del bollettino (H2–H3, 28 voti nella ricostruzione del 12/12) letti carta per carta (esito del §73, D379): in otto carte la causa sono vendite di un'altra stampa o di un altro prodotto assegnate dalla fonte alla carta sbagliata.

**Già visto prima di registrare (detto apertamente).** Le vendite di queste otto carte, lette l'11–12/12: Latias ☆ `ex8-105` (promo dei Mondiali 2006), Alakazam `ja:unnumbered-promos-65` (Ancient Mew), Pikachu `ja:melee-pokemon-scramble-7` ("Charizard GX Detective Pikachu #007"), Scyther `ja:vending-machine-series-3-green-123` (gift set Red/Green), Lt. Surge's Jolteon `ja:leaders-stadium-135` (promo CoroCoro), Cyndaquil `ja:gold-silver-to-a-new-world-155` (promo Champion Road), Mew `ja:pcg-promos-80` (una vendita di Deoxys), Blissey `neo3-2` (una vendita di Blissey V). Nessun'altra misura.

**Regola.** Una vendita assegnata dalla fonte (`accept_assigned`) è esclusa, per le carte inglesi e giapponesi, quando il titolo contiene (parola intera, maiuscole indifferenti):
- "world championship(s)" o "worlds" seguito da un anno, se l'id della carta non contiene `world-champ`;
- "ancient mew", per tutte le carte;
- "corocoro", se l'id della carta non contiene `corocoro` né `promo`;
- "champion road", se l'id non contiene `champion-road`;
- "gift set" o "gift box", se l'id non contiene `gift`;
- "detective pikachu", se l'id non contiene `detective-pikachu`.
Il resto del lettore non cambia. Interruttore `SLABWISE_S80`, spento finché non passa.

**Criteri** (tutti; soglie fissate ora):
- **S1**: delle vendite tolte in più (tutte se al massimo 60, altrimenti 60 a caso, seme 80), lette a mano, almeno il 95% è di un'altra stampa o di un altro prodotto.
- **S2**: nessuna carta perde più del 20% delle sue vendite PSA dell'ultimo anno, salvo le carte in cui la lettura a mano di tutte le tolte conferma che sono di un'altra stampa (elencate nell'esito).
- **S3**: errore mediano sulla vendita successiva, in ogni fascia di liquidità, non peggiore dell'1% rispetto al campione (stesso motore del sito, stesse vendite in comune).
**Esito**: se passano, la regola si accende al primo giro (P12) e i voti fuori scala del bollettino si ricontano alla ricostruzione successiva.

### §80: esito (12 dicembre 2026, D383)
Prova del 12/12 (workflow «Prova §73», prova=s80; `results/s80/summary.json`, campione nel repository privato `data/raw/eccezioni/s80_campione.json`). La regola toglie 8.650 vendite.
- **S1 non passa**: delle 60 tolte lette a mano, solo 2 sono di un altro prodotto (Ponyta e Poliwrath del Red/Green Gift Set su carte Vending). Le altre 58 sono della carta giusta: la parola del prodotto è il nome della carta stessa, con un id che non la contiene. Ci sono la Detective Pikachu `ja:sv-p-098` (2.333 vendite tolte su 2.335), la Charizard-GX Detective Pikachu `smp-SM195`, le promo CoroCoro `ja:s-p-265` e `ja:xy-p-030`, e la Lugia dei Mondiali `ja:l-p-047`. Risultato: 2 su 60 (3%) contro il 95%.
- **S2 non passa**: 19 carte perdono più del 20% delle vendite, e la lettura a mano non conferma le prime 5.
- **S3 passa**: rapporti alta 1,000, media 0,9995, bassa 1,0009.
Non adottata. Le eccezioni per id non bastano: i promo che sono quel prodotto (Detective Pikachu, CoroCoro, Mondiali) hanno id con il numero della serie promo, non con il nome del prodotto. Una regola nuova dovrà avere l'elenco delle carte che sono quel prodotto, scritto a mano prima della misura.

## §69 (registrato il 13 dicembre 2026, prima del codice e della misura). SlabDex di tutte le lingue (D339)

Il D339 rimandava a questa prova senza averla scritta: la si registra qui, a catalogo sigillato (D380), prima di qualsiasi conto.

**Domanda.** Lo SlabDex con le stampe giapponesi e cinesi nei posti della loro era rappresenta il mercato di tutte le lingue meglio di quello di oggi, che è solo inglese, senza diventare instabile?

**Dati.** Le stime settimanali della ricostruzione completa a tappe (D385), dalla base comune degli indici a oggi. Tutti i bracci si calcolano dopo il ciclo, con le vendite del finestrino contate dalle vendite pulite (come gli indici per Pokémon, D324), così hanno le stesse regole:
- **A**: lo SlabDex di oggi, cioè solo stampe inglesi, 60 voci, quote per era (D250);
- **Q**: le stesse regole, ma le stampe giapponesi e cinesi entrano nella quota della loro era;
- **M**: la media semplice degli indici d'era, Giappone e Cina (questo solo se ha almeno 10 cinesi con prezzo). Serve da metro del mercato di tutte le lingue.

**Criteri** (tutti devono passare):
- **X1 vicinanza al mercato**: la mediana, su tutte le settimane, di |rendimento a 13 settimane di Q − quello di M| è minore della stessa misura per A;
- **X2 stabilità**: la volatilità di Q (variazioni settimanali in log, ultime 26 settimane, ×√52) non supera 1,5 volte quella di A;
- **X3 niente salti**: nessuna variazione settimanale di Q oltre ±15%.

**Solo riportato**: la quota di stampe asiatiche nel paniere di Q a ogni ribilanciamento, e quante cinesi hanno un prezzo.

**Adozione.** Se X1–X3 passano, Q diventa lo SlabDex del sito e A diventa lo "SlabDex inglese"; l'indice Cina si pubblica con almeno 10 cinesi con prezzo. Se no, lo SlabDex resta A. Le soglie non si cambiano dopo aver visto i risultati.

### §78, nota del 13 dicembre (prima di qualunque conto)
Il §78 si misura come il §69: dopo il ciclo, sulle stime della ricostruzione completa a tappe (D385), con le vendite del finestrino contate dalle vendite pulite per il campione e per la variante T.

### §69 e §78: esiti (14 dicembre 2026, D386)
Misurati sulle stime della ricostruzione completa a tappe del 13/12 (D385), nella ricostruzione del sito con `ix_arms` (run 49156390260, artifact `ix-arms`), 194 settimane.
- **§69 passa.** X1: mediana dello scarto a 13 settimane dal metro M di 0,0245 per Q contro 0,0366 per A. X2: volatilità 0,205 per Q contro 0,217 per A (il limite era 1,5 volte). X3: variazione settimanale massima di Q del 6,9%. Le stampe asiatiche nel paniere di Q sono il 23–32% negli ultimi ribilanciamenti; 24 cinesi hanno un prezzo. Adottato: Q diventa lo SlabDex, A diventa lo SlabDex inglese, l'indice Cina si pubblica.
- **§78 non passa.** T1 passa (ricambio giù del 33%) e T4 passa (margine giù del 4%). T2 no: lo scarto sul rendimento a 52 settimane supera i 5 punti per Classica (9,7), Giappone (−5,2), Scarlatto e Violetto (13,6) e SlabDex (7,4). T3 no: la quota minima nel campione è sotto l'80% per Di mezzo, Giappone, Scarlatto e Violetto e Spada e Scudo. Non adottato: i panieri restano rifatti a ogni ribilanciamento.

## §82 (registrato il 14 dicembre 2026, prima del codice e della misura). Radar delle carte (D384, D387)

**Domanda.** Le carte che il radar trova oltre la posizione 2.400 e che passano la misura (20 vendite PSA riconosciute in un anno, D382) sono davvero quella carta, e non doppioni di carte che abbiamo già?

**Dati.** Le carte del radar arrivate a "pronta_radar" nelle corse del Candidate dal 14 dicembre, finché sono almeno 50 (o tutte quelle che ci sono il 31 dicembre, se meno).

**Criteri** (tutti devono passare):
- **R1 precisione**: 50 carte prese a caso (seme 82) e, per ognuna, 5 vendite riconosciute prese a caso, lette a mano. Almeno 47 carte su 50 hanno tutte e 5 le vendite della carta giusta e del voto giusto;
- **R2 niente doppioni**: nessuna carta "pronta_radar" è già nel catalogo sotto un altro id, a parità di nome, set e numero (controllo automatico, più a mano i casi dubbi);
- **R3 lingua**: nessuna delle 250 vendite lette in R1 è di un'altra lingua.

**Adozione.** Se R1–R3 passano, le carte "pronta_radar" passano a "pronta" e seguono la strada normale (lista di approvazione di Oscar, controlli del motore). Se no, restano ferme e si guarda il motivo. Le soglie non si cambiano dopo aver visto i risultati.

**Esito §82 (16 dicembre 2026; 79 carte in «pronta_radar»; lettura in `data/raw/eccezioni/s82_lettura.json` del repository privato).** **Non passa.**
- R1: 44 carte su 50, sotto 47. Nessuna vendita è di un'altra carta o di un altro voto. In 6 carte almeno un titolo non dice quale stampa sia (senza numero, con un'altra variante dello stesso Pokémon nel set), oppure è troppo scarno («PSA 9 flareon»).
- R2: nessun doppione: passa.
- R3: nessuna vendita di un'altra lingua: passa.

Le carte restano ferme (D396). Le soglie non cambiano: serve una prova nuova, registrata prima.

## §83 (registrato il 15 dicembre 2026, prima del codice e della misura). Annunci di Yahoo! Auctions per la Slabvalve (D388)

**Domanda.** Il lettore dei titoli riconosce negli annunci attivi di Yahoo! Auctions la carta e il voto giusti, abbastanza da contare le copie in vendita?

**Dati.** 30 carte giapponesi del catalogo con nome giapponese e almeno 5 vendite PSA 10 in 90 giorni, prese a caso con il seme 83. Per ognuna, la ricerca "PSA10 <nome> <numero>/<totale>" del giorno della prova, al massimo 50 annunci.

**Criteri** (tutti devono passare):
- **Y1 precisione**: degli annunci che il lettore assegna alla carta e al PSA 10, letti tutti a mano, almeno il 95% è proprio quella carta in PSA 10, non un'altra stampa, un altro voto, un lotto o una carta non gradata;
- **Y2 copertura**: almeno 20 carte su 30 hanno almeno un annuncio riconosciuto (altrimenti la fonte serve a poco);
- **Y3 niente annunci doppi**: lo stesso annuncio non si conta due volte nella stessa carta.

**Solo riportato**: la quota di annunci trovati dalla ricerca che il lettore scarta, con i motivi.

**Adozione.** Se Y1–Y3 passano, i conteggi entrano nella Slabvalve delle carte giapponesi secondo il D388. Se no, si guarda il motivo e la fonte resta fuori. Le soglie non si cambiano dopo aver visto i risultati.

### §83: esito (15 dicembre 2026, D389)
Campione nel repository privato, `data/raw/eccezioni/s83_campione.json`.
- **Prima corsa annullata, prima di leggere i titoli.** Il filtro delle carte prendeva anche i nomi inglesi con "(giapponese)", e la ricerca in inglese non trovava niente (3 carte su 30). Era un errore del codice rispetto ai dati registrati ("carte con nome giapponese"): corretto il filtro, rifatta la scelta con lo stesso seme 83 su 177 carte con nome giapponese e almeno 5 PSA 10 in 90 giorni. Le soglie non sono cambiate.
- **Y1 passa al limite: 190 annunci giusti su 200 tenuti (95,0%).** I 10 sbagliati sono tutti lotti di più carte ("2枚セット", "連番"): 4 della Hiroshima Pikachu, uno a testa per Eevee ex, Tyranitar, Iono, Ivysaur, Psyduck e Mega Charizard X ex.
- **Y2 passa: 24 carte su 30 hanno almeno un annuncio riconosciuto.**
- **Y3 passa: nessun annuncio contato due volte.**
- **Solo riportato:** 974 annunci trovati, 200 tenuti. Gli altri sono di un'altra carta, di un altro voto o di un altro ente.

Adottato secondo il D388. Visto che i lotti sono l'unico errore, una regola che li scarta (§83b) si registra a parte prima di misurarla.

## §83b (registrato il 15 dicembre 2026, prima del codice e della misura). Lotti negli annunci giapponesi (D389)

**Regola.** Un annuncio il cui titolo dice più copie o più carte ("N枚セット", "N枚組", "連番", "まとめ", "セット売り") non si conta: non è una copia sola della carta.

**Dati.** Un campione nuovo, diverso da quello che ha suggerito la regola: 30 carte prese con il seme 831 fra le stesse 177 del §83, escluse le 30 del §83.

**Criteri** (tutti devono passare):
- **L1 precisione**: degli annunci tenuti con la regola, letti tutti a mano, almeno il 98% è proprio la carta in PSA 10, copia singola;
- **L2 niente perdite**: la regola toglie al massimo il 3% degli annunci di una copia sola (letti a mano fra quelli tolti).

**Adozione.** Se L1 e L2 passano, la regola entra nel conteggio del D389. Le soglie non si cambiano dopo aver visto i risultati.

### §83b: esito (15 dicembre 2026, D390)
Campione nuovo (seme 831, 30 carte diverse da quelle del §83) nel repository privato, `data/raw/eccezioni/s83b_campione.json`. Il lettore tiene 289 annunci e la regola ne toglie 22.
- **L1 passa: 264 giusti su 267 (98,9%).** I 3 sbagliati che restano: due carte nello stesso annuncio senza la parola del lotto (Detective Pikachu più Typhlosion) e due voti di altri enti con "PSA10" nel titolo ("ARS10+", "BGS9.5 … PSA10 相当").
- **L2 passa: dei 22 annunci tolti, nessuno è una copia sola.**

Adottata: `LOT_ON = True` nel conteggio del D389.

## §84 (registrato il 15 dicembre 2026, prima del codice e della misura). Salite lente di un voto (D391)

**Domanda.** Un secondo controllo del salto di voto, sulle ultime vendite del voto e con soglie più strette, riporta il valore vicino alle vendite nei voti che salgono piano, senza peggiorare il resto?

**Riferimento.** R = il motore del sito (v1.20, revisione sulle vendite recenti, vendite confermate), sulle vendite di oggi con lo storico.

**Braccio S.** R più un secondo controllo, per ogni voto senza salto trovato dal controllo D206: le ultime vendite del voto (fino a 8, nelle ultime 13 settimane, tutte dopo l'ultimo salto di quel voto, almeno 5); salto se |mediana dei residui| > 0,5 e almeno l'80% dei residui ha il segno della mediana e almeno metà della sua ampiezza.

**Criteri** (tutti):
- S1: R1 = 0.
- S2: E2r ≤ 3 e non più di R.
- S3: differenza dell'errore medio |log| sulle vendite valutate in entrambi, estremo alto dell'intervallo al 95% (bootstrap per carta) ≤ +0,2 punti.
- S4: copertura della banda all'80% non sotto quella di R meno 1 punto e non sopra il maggiore tra 85% e quella di R.
- S5: voti nascosti sul sito (senza vendite proprie, in revisione, PSA 10 "Stimato") non più di R.
- S6 (lo scopo): voti con ≥ 5 vendite in 90 giorni e valore sotto metà o sopra il doppio della mediana di quelle vendite: almeno il 25% in meno di R.

**Adozione.** Se S passa tutto, diventa la v1.21 con il via libera di Oscar (tocca `motore/model.py`). Se no, resta la v1.20 e i voti restano «In revisione».

**Esito §84 (15 dicembre 2026, run 49554022326, ramo prova-s84; results/s84/summary.json sul ramo).** S **non passa**.
- S1: R1 = 4 (anche R ha 4): non passa.
- S2: E2r 313 contro 331 di R: migliora, ma resta sopra 3: non passa.
- S3: −0,012 punti (IC 95% da −0,016 a −0,009): passa.
- S4: copertura 77,65% contro 77,62%: passa.
- S5: voti nascosti 1.898 contro 1.908: passa.
- S6 (lo scopo): voti lontani 39 contro 37 di R. Ne toglie 3 (dp3-15 PSA 9, ja:tag-team-gx-tag-all-stars-58 PSA 10, lc-88/reverse PSA 7) e ne crea 5 nuovi: non passa.

Nota: S1 e S2 non li passa nemmeno R. Sono soglie scritte quando il catalogo era più piccolo. Non le cambio dopo aver visto i risultati: se vanno riviste, serve una voce nuova prima di un'altra prova. Resta la v1.20 e i voti lontani restano «In revisione».

## §85 (registrato il 16 dicembre 2026, prima del codice e della misura). La carta o l'era che seguono più in fretta (D393)

**Domanda.** Un modello che segue più in fretta il livello della carta, o dell'era, riporta vicino alle vendite i voti che restano indietro quando il mercato sale, senza peggiorare il resto?

**Riferimento.** R = il motore del sito (v1.20), sulle stesse vendite, con lo stesso codice del ramo prova-s85.

**Bracci** (ognuno è R più una sola modifica):
- **C, salto lento per carta.** Si usano le vendite di tutti i voti della carta nelle ultime 13 settimane, dopo l'ultimo salto della carta: le ultime 15, purché siano almeno 8. Si registra un salto della carta se la mediana degli scarti in log, rispetto alla stima precedente, è oltre ±0,25 e almeno il 75% degli scarti ha lo stesso segno e almeno metà della mediana. La varianza del salto è J = mediana², come in D155.
- **E, era più rapida.** tau_f moltiplicato per 4 dopo la calibrazione.
- **D, carta più rapida.** q_L moltiplicato per 4 dopo la calibrazione.

**Criteri** (tutti, per ciascun braccio):
- T1: R1 non più di R.
- T2: E2r non più di R.
- T3: differenza dell'errore medio |log| sulle vendite valutate in entrambi; l'estremo alto dell'intervallo al 95% (bootstrap per carta) deve essere ≤ +0,2 punti.
- T4: copertura della banda all'80% non sotto quella di R meno 1 punto, e non sopra il maggiore tra 85% e quella di R.
- T5: voti nascosti sul sito non più di R.
- T6 (lo scopo): voti con ≥ 5 vendite in 90 giorni e valore sotto metà o sopra il doppio della mediana di quelle vendite: almeno il 25% in meno di R.

Da riportare, senza soglia: la mediana del rapporto tra valore e mediana a 90 giorni, su tutti i voti con ≥ 5 vendite.

**Adozione.** Se passano più bracci, si sceglie quello con meno voti lontani (T6) e, a parità, con l'errore medio più basso (T3). Poi serve il via libera di Oscar. Se non ne passa nessuno, resta la v1.20.

## §86 (registrato il 16 dicembre 2026, prima del codice e della misura). Radar con il numero nel titolo (D397)

**Domanda.** Con il numero obbligatorio nel titolo per le carte del radar che hanno un'altra stampa dello stesso Pokémon nel set, le vendite riconosciute sono davvero della carta giusta?

**Dati.** Tutte le carte del radar in «pronta_radar» o «in_valutazione» il 16 dicembre, rimisurate con la regola nuova: entrano nella prova quelle che arrivano ancora a 20 vendite PSA riconosciute in un anno (D382).

**Criteri** (gli stessi del §82, su un campione nuovo; tutti devono passare):
- R1: 50 carte prese a caso (seme 86), o tutte se sono meno di 50; per ognuna 5 vendite riconosciute prese a caso, lette a mano. Almeno 47 carte su 50 (il 94%, se sono meno di 50) hanno tutte e 5 le vendite della carta giusta e del voto giusto. Un titolo che non permette di dire quale stampa sia conta come non giusto, come nel §82.
- R2: nessuna carta è già nel catalogo sotto un altro id.
- R3: nessuna delle vendite lette è di un'altra lingua.

**Adozione.** Se passa, le carte passano a «pronta» e seguono la strada normale (lista di Oscar). Se no, restano ferme.

**Esito §86 (16 dicembre 2026; lettura in `data/raw/eccezioni/s86_lettura.json` del repository privato).** **Passa.**
- Carte rimisurate: 112. Arrivano a 20 vendite: 99. In attesa di vendite: 12. In attesa di coerenza: 1.
- R1: 49 su 50, soglia 47. L'unica dubbia è «Dragonite GX PSA 10 - 2018 SM ENG», senza numero né set. In un'altra carta un titolo dice «Full Art», ma la carta ha una sola stampa nel set: è giusta.
- R2: nessun doppione.
- R3: nessuna vendita di un'altra lingua (alcuni titoli sono in tedesco o in cinese, ma la carta è quella giusta).

Adottato (D398).

**Esito §85 (16 dicembre 2026, run 49734354335, ramo prova-s85).** **Nessun braccio passa.** R ha R1 = 4, E2r = 359, 1.911 voti nascosti e 46 voti lontani; il rapporto mediano tra valore e mediana a 90 giorni è 0,926.
- **C, salto lento per carta.**
  - Passano T1 (4), T2 (354), T3 (−0,013 punti, IC da −0,021 a −0,003) e T4 (77,63% contro 77,60%).
  - Non passano T5 (1.922 voti nascosti) e T6 (46 voti lontani, nessuna riduzione).
  - Rapporto mediano: 0,926.
- **E, era ×4.**
  - Passano T1 (4), T3 (IC da −0,002 a +0,005) e T4 (77,59%).
  - Non passano T2 (373), T5 (1.914) e T6 (47).
  - Rapporto mediano: 0,923.
- **D, deriva della carta ×4.**
  - Passano T1 (0), T3 (+0,12 punti, IC fino a +0,14) e T4 (79,1%).
  - Non passa T2 (473).
  - T5 e T6 non si misurano: la costruzione del sito ha superato le 6 ore ed è stata fermata. Già questo esclude il braccio, perché il sito non si costruisce in tempo.

Resta la v1.20. Nessuna delle tre velocità sposta il rapporto mediano, che resta 0,92-0,93: il divario dalle vendite non sembra un problema di velocità del modello.

## §87 (registrato il 18 dicembre 2026, prima del codice e della misura). Controlli d'ingresso con i parametri del sito (D403)
**Domanda.** I controlli del motore di Approva danno lo stesso verdetto se, invece di ricalibrare, usano i parametri calibrati dell'ultima costruzione del sito?

**Banco.** Le 40 carte del radar del giro del 17-18 dicembre (run 50130007050). In quel giro i controlli calibrati ne hanno tolte 6 (basep-50, dv1-5, ecard2-H26, ex1-11, ex3-8, ex5-100) e ne hanno fatte entrare 34. Per la prova, le 6 carte tolte si rileggono con gli stessi passi di `add_batch.py` (senza controlli e senza salvare nulla). Poi `real_r1.py` gira, con le stesse opzioni del sito (`--adopted --v120`), sulle vendite di tutte le 40, prendendo i parametri da `results/engine_params.json`.

**Criteri (tutti).**
- P1: fra le 40, i controlli tolgono esattamente le stesse 6 carte.
- P2: le 34 entrate non hanno nessuna voce segnalata (né E2r né R1).
- P3: il passo di `real_r1.py` dura meno di 2 ore.

**Se passa:** i controlli di Approva usano i parametri del sito. Se `results/engine_params.json` manca o è più vecchio di 14 giorni, i controlli ricalibrano come prima. **Se non passa:** resta tutto com'è, con 20 carte del radar per giro (D401). I dati sono di un giorno più nuovi di quelli del giro di riferimento: è la differenza attesa e non cambia i criteri.

**Esito §87 (18 dicembre 2026, run 50313480592).** **Non passa.**
- P1 non passa: i controlli con i parametri del sito tolgono 5 delle 6 carte (basep-50, ecard2-H26, ex1-11, ex3-8, ex5-100). dv1-5, riletta con 26 vendite, non viene segnalata.
- P2 passa: nessuna delle 34 entrate ha voci segnalate.
- P3 passa: 25 minuti (1.516 secondi) contro le oltre 5 ore e 20 dei controlli calibrati.

Parametri del sito usati: q_L 0,0025, q_d 0,0001, sigma_e 0,15, sigma_q 0,09, tau_f 0,02. Con questo banco non si può dire se la differenza su dv1-5 venga dai parametri o dal giorno di vendite in più. I controlli restano calibrati, con 20 carte del radar per giro (D401). Il Sito continua a scrivere `results/engine_params.json`, che non è usato.

## §88 (registrato il 18 dicembre 2026, prima del codice e della misura). Controlli calibrati e con i parametri del sito sugli stessi dati (D403)
**Domanda.** Nel §87 dv1-5 è passata, ma i dati erano di un giorno più nuovi di quelli del giro di riferimento. La differenza viene dai parametri o dai dati?

**Banco.** Come nel §87: le 40 carte del giro del 17-18 dicembre, con le 6 tolte rilette senza controlli e senza salvare. Un solo file di vendite (`build_sales.py`, come in `add_batch.py`). Su quel file `real_r1.py --adopted --v120` gira due volte: (A) calibrato come oggi e (B) con `--site-params` (i parametri dell'ultima costruzione del sito).

**Criteri (tutti).**
- Q1: fra le 40 carte, A e B tolgono esattamente le stesse carte.
- Q2: su tutto il catalogo, le carte con almeno una voce segnalata (E2r o R1) differiscono fra A e B per al massimo il 5% delle carte segnalate da A (differenza simmetrica).
- Q3: B dura meno di 2 ore.

**Se passa:** i controlli di Approva usano i parametri del sito (D403, `GATE_SITE_PARAMS`), con il ritorno alla calibrazione se il file manca o ha più di 14 giorni. **Se non passa:** restano calibrati, con 20 carte del radar per giro. Se A non finisce nel tempo del job, la prova non è misurabile e resta tutto com'è.

**Esito §88 (19 dicembre 2026, run 50363757749).** **Passa.**
- Q1 passa: fra le 40 carte, A (calibrato) e B (parametri del sito) tolgono le stesse 5 carte: basep-50, ecard2-H26, ex1-11, ex3-8, ex5-100.
- Q2 passa: su tutto il catalogo A segnala 272 carte e B 270. La differenza è di 2 carte (gym2-13, svp-208), lo 0,7%.
- Q3 passa: B ha preso 34 minuti, A 4 ore e 41 minuti.

Anche i controlli calibrati, sugli stessi dati, lasciano passare dv1-5: la differenza del §87 veniva dal giorno di vendite in più, non dai parametri. D403 adottata.

## §89 (registrato il 19 dicembre 2026, prima del codice e della misura). SlabRange con più peso alle vendite recenti (D404)
**Perché.** Nel secondo giro del §65 la variante P copre il 78,3% in totale, ma Classica è al 70,1% e Di mezzo al 70,7%, gli stessi valori di novembre. Le altre ere sono fra il 76,7 e l'81,0%.

**Bracci.**
- P: la forchetta adottata (D308), cioè il riferimento.
- E1: come P, ma ogni scarto delle 52 settimane prima della vendita pesa 0,5^(età in settimane / 13), sia per la carta × voto sia per l'era × fascia. I percentili 10 e 90 sono pesati; la mescolanza (n q_carta + 10 q_gruppo) / (n + 10) usa ancora il numero di vendite n.

**Banco.** Come il §65: le stesse vendite giudicate, dal 1° novembre 2025, con probabilità di essere genuine ≥ 0,5, e lo stesso campione A, ricalcolato nello stesso giro per entrambi i bracci.

**Criteri per E1 (tutti).**
- S1: copertura 78–82%.
- S2: ogni terzile della larghezza 75–85%.
- S3: correlazione di rango fra larghezza e scarto ≥ quella di A + 0,10.
- S7: valore dentro la forchetta ≥ 99%.
- S8: ogni era fra il 75 e l'86%.
- S9: nessuna era che con P sta già fra il 75 e l'86% scende di più di 2 punti rispetto a P.
- S10: larghezza mediana ≤ 1,15 volte quella di P.

**Se passa** due volte (ora e al giro mensile di gennaio, D265): E1 diventa lo SlabRange del sito. **Se non passa:** resta P. Codice: `scripts/slabrange_e_test.py`, workflow «Prova SlabRange» con `prova = e`.

**Esito §89 (20 dicembre 2026, run 50530268656, `results/slabrange/summary_E.json`, 1.261.449 vendite giudicate): E1 non passa (manca S8).**
- S1: 78,0% (P 78,2%). Sì.
- S2: terzili 78,7%, 77,9%, 77,4%. Sì.
- S3: correlazione 0,350 (A 0,215). Sì.
- S7: valore dentro la forchetta 99,6%. Sì.
- S8: Classica 72,7% (P 69,9%) e Di mezzo 72,3% (P 70,4%) restano sotto il 75%. **No.**
- S9: nessuna era perde più di 2 punti (Moderna −0,6, Scarlatto e Violetto −0,6, Spada e Scudo −1,0). Sì.
- S10: larghezza mediana 0,406 contro 0,415 di P. Sì.

Il peso alle vendite recenti recupera 2–3 punti nelle due ere, non abbastanza. Resta P.

## §90 (registrato il 21 dicembre 2026, prima del codice e della misura). SlabRange E3: pesi recenti e un fattore per era (D404)
**Perché.** Nel §89 E1 porta Classica al 72,7% e Di mezzo al 72,3%, ma non al 75%. Oscar: «Prova solo E3».

**Bracci.**
- P: la forchetta adottata, cioè il riferimento.
- E3: i percentili 10 e 90 di E1 (mezza vita di 13 settimane, §89), moltiplicati per un fattore k proprio di ogni era. La forchetta diventa [k·q10, k·q90] intorno al valore, quindi si allarga o si stringe dai due lati.
  - Il fattore si fissa solo sulle vendite giudicate dal 1° novembre 2025 al 31 maggio 2026 (finestra di taratura). In ogni era si prende il k, a passi di 0,01 fra 0,80 e 1,60, che porta la copertura di E1 più vicino all'80%.
  - Le vendite dal 1° giugno 2026 (finestra di giudizio) non servono a fissare nulla.

**Banco.** Come il §89: stesse vendite e stesso campione A, ricalcolato nello stesso giro.

**Criteri (tutti), sulla sola finestra di giudizio e per E3 contro P nella stessa finestra.** Sono gli stessi del §89:
- S1: copertura 78–82%.
- S2: ogni terzile della larghezza 75–85%.
- S3: correlazione di rango fra larghezza e scarto ≥ quella di A + 0,10.
- S7: valore dentro la forchetta ≥ 99%.
- S8: ogni era fra il 75 e l'86%.
- S9: nessuna era che con P sta già fra il 75 e l'86% scende di più di 2 punti.
- S10: larghezza mediana ≤ 1,15 volte quella di P.

**Se passa** due volte (ora e al giro mensile di gennaio, D265, con i fattori ritarati allo stesso modo sulla finestra di taratura di quel giro): E3 diventa lo SlabRange del sito, con i fattori ritarati a ogni giro mensile. **Se non passa:** resta P. Codice: `scripts/slabrange_e_test.py` con `--e3`, workflow «Prova SlabRange» con `prova = e3`.

**Esito §90 (21 dicembre 2026, run 50757830734, `results/slabrange/summary_E3.json`): E3 non passa (mancano S1, S8 e S9).**

Finestra di giudizio: 658.223 vendite dal 1° giugno 2026. Fattori tarati fino a maggio: Classica 1,09, Di mezzo 1,05, Giappone 1,04, Vintage 1,02, Moderna 0,97, Scarlatto e Violetto 0,96, Spada e Scudo 0,94.

- S1: copertura 75,8% (P 76,0%). **No.**
- S2: terzili 75,4%, 75,8%, 76,3%. Sì.
- S3: correlazione 0,362 (A 0,201). Sì.
- S7: valore dentro la forchetta 99,7%. Sì.
- S8: Classica 73,4% (P 66,5%), Di mezzo 70,3% (P 65,9%), Moderna 73,6%, Spada e Scudo 74,3%. **No.**
- S9: Spada e Scudo scende da 77,7% a 74,3% (−3,4 punti). **No.**
- S10: larghezza mediana 0,400 contro 0,408 di P. Sì.

Da notare: da giugno anche P copre solo il 76,0%, e Classica e Di mezzo stanno al 66%. I fattori fissati prima di giugno non anticipano il periodo della corsa. Resta P.


## 91. Titolo e stampa, prova diagnostica del 21 dicembre 2026

Prima di eseguire il filtro. I 12 casi già esaminati tra 30 proposte sono sviluppo,
non validazione. Provare prima esempi sintetici con e senza conflitto, poi le letture
§82 e §86, separando carte giuste da dubbie, deduplicando per carta, titolo, voto e data.
Obiettivo per mantenere la proposta in prova: nessun allarme sui controlli sintetici
corretti o sulle carte giudicate giuste e conservazione dei titoli promo coerenti.
Qualunque allarme sui controlli va ispezionato. I giudizi storici sono a livello carta,
non una certificazione di ogni transazione. Riportare copertura e astensioni.
Sull'archivio proposte dei 30 aggiornamenti più recenti, deduplicare per ID e isolare le
30 proposte iniziali. Non chiamare falsi positivi le vendite non giudicate.
Calcolare esclusivamente scenari individuali dai rapporti già forniti da D275,
mai sommarli. Nessun criterio di adozione automatica. Prima di escludere occorrono
test sul mercato simulato, verifica delle vendite successive per liquidità e ricalcolo
congiunto a parità di dati.

### §91b · Correzione del formato dopo la prima lettura
La prima versione fallisce il controllo (10 allarmi tra 448 righe di carte giudicate giuste).
Normalizzare gli zeri a sinistra anche dopo la barra, astenersi se il denominatore
è più corto del previsto, separare i suffissi di gioco e il simbolo stella dal nome.
Stesso criterio di prova. Il riuso del campione è regressione e non conferma indipendente.

### Esito diagnostico del 21 dicembre
13 test mirati superati. Su 483 righe deduplicate, 448 riferite a carte classificate
giuste (279 senza segnale, 169 non valutabili) e 35 a carte dubbie (20 senza segnale,
15 non valutabili). Nessun allarme residuo su questo campione riutilizzato.
Tra le 30 proposte di partenza il filtro ritrova i 12 casi esaminati. Sulle altre 19
vendite distinte dei 30 aggiornamenti dal 12 al 21 dicembre segnala 2 ulteriori titoli.
Totale 49, dei quali 14 da verificare, 22 senza segnale, 13 non valutabili.
Nessuna etichetta di verità dedotta dal solo titolo. Conferma indipendente assente.
Nessuna esclusione e nessuna adozione.
