# I 32 voti lontani dalle loro vendite
Stato: chiusa il 16/12. Prove §84 e §85 non passate (D392, D399); il valore è centrato fuori campione, nessuna modifica al modello

## Perché
Dopo la ricostruzione completa (D385) restano 32 coppie carta/voto con almeno 5 vendite in 90 giorni, in cui il valore del modello è meno della metà della mediana di quelle vendite. Sul sito non mostrano un numero sbagliato: hanno già `off` (D98) e compaiono come «In revisione». Però sono 32 carte senza prezzo, e capire la causa serve a ridurle.

## Prima lettura (15/12, vendite fino al 3/12)
Ho letto le vendite da agosto, separando eBay e mercati online da una parte e case d'asta dall'altra:
- **Salita forte, 11 voti** (per esempio pl3-143 PSA 10, dp6-144 PSA 9, ru1-6 PSA 9, dp3-15 PSA 9). Da settembre la mediana è 2–4 volte quella di maggio–luglio, con vendite che vanno tutte nella stessa direzione. Il modello sta a metà strada, perché segue i salti con prudenza.
- **Mercati divisi, 3 voti** (pl4-97 PSA 10, neo3-7 PSA 10, dp6-14 PSA 7). Le mediane di eBay e delle case d'asta sono distanti più del doppio. Può essere un'altra stampa con lo stesso numero, come per `venue_split`, che però oggi scatta solo sopra la sua soglia.
- **Da rileggere, 18 voti.** In 4 di questi le vendite recenti vanno già verso il modello. Per gli altri (per esempio le reverse di Legendary Collection e gym1-11/1st PSA 8) la copia delle vendite che ho in locale è vecchia e non li contiene. Vanno riletti con le vendite di oggi.

## Cosa deve fare
- Rileggere tutti e 32 i voti con le vendite di oggi e dare a ciascuno una classe: salita, mercati divisi, vendite fuori posto, altro.
- Per le salite: registrare **prima** in BACKTEST_PROTOCOL un criterio per una risposta più rapida quando le vendite di 90 giorni sono concordi. Poi provarlo. Si adotta solo se passa.
- Per i mercati divisi: controllare a mano titoli e certificati. Se è un'altra stampa, si sistema nel catalogo, non nel modello.

## Cosa non fa
- Non tocca `motore/model.py` senza il tuo via libera.
- Non chiama errori le vendite registrate.
- Non cambia soglie dopo aver visto i risultati.

## Finito quando
- [ ] I 32 voti hanno una classe, letta sulle vendite di oggi.
- [ ] Il criterio per le salite è registrato prima di provarlo, con il suo esito.
- [ ] I mercati divisi sono controllati a mano, con le conclusioni scritte qui.

## Decisioni da Oscar
- 15/12: «si va bene, sii piu rapido». Registrati D391 e §84; la prova gira sul ramo prova-s84 (run 49554022326, circa 6-7 ore: la calibrazione del sito da sola ne prende quasi 4).

## Esito della prova
- §84 (D392): non passa. 37 voti lontani con R, 39 con S. Il controllo sulle ultime vendite ne sistema 3 e ne sposta 5 nuovi. La strada del modello per ora è chiusa. Prossimo passo: guardare a mano i mercati divisi e le vendite di oggi dei 37 voti, partendo dal catalogo e non dal modello.
- R1 = 4 ed E2r = 331 anche sul motore del sito, con il catalogo completo: le soglie del protocollo vanno ripensate (voce nuova prima di misurare).

## Seconda lettura (16/12, vendite fino al 6/12, motore del sito della prova §84)
Sono 37 voti lontani: tutti hanno almeno 5 vendite in 90 giorni e un valore sotto la metà della loro mediana o sopra il doppio. Li ho confrontati con la mediana delle **ultime 3 vendite**:
- **11 sono già vicini alle ultime vendite** (entro 1,5 volte). Esempi: Nidoqueen reverse PSA 10, 7.458 contro 9.900; Charizard G LV.X PSA 10, 32.539 contro 45.600; Mew dp3-15 PSA 9, 3.352 contro 3.150. Sono picchi di settembre e ottobre già sgonfiati. Lontano è la mediana di 90 giorni, che contiene ancora il picco, mentre il modello segue la discesa.
- **26 sono ancora lontani**, quasi tutti con il valore a circa metà delle ultime vendite (da 0,4 a 0,6 volte). Sono soprattutto voti intermedi (PSA 7, 8 e 9) di carte vintage, con 5-18 vendite coerenti. Esempi: Giratina ◇ PSA 10 giapponese, 329 contro 720; Ho-Oh col1-SL5 PSA 9, 2.897 contro 5.400; ru1-6 PSA 9, 2.225 contro 4.680. Il sospetto è il rapporto tra i voti della stessa carta, che tiene in basso il voto intermedio quando il suo mercato va per conto suo. È da verificare, non è una conclusione.
- I «mercati divisi» della prima lettura non reggono sulle vendite nuove. Gengar LV.X PSA 10 non ha vendite eBay negli ultimi 90 giorni e all'asta va da 60 a 240 mila, in discesa.

Controllo del sospetto (16/12): **non è il rapporto tra voti**. Nelle carte dei 26 voti lontani, tutti i voti della carta stanno sotto la mediana delle loro vendite da settembre, quasi sempre tra 0,4 e 0,8 volte. Per esempio pl4-97 va da 0,25 a 0,62 su quattro voti, lc-19/reverse da 0,52 a 0,84. È la carta intera che resta indietro.

Su tutto il catalogo (8.570 voti con almeno 5 vendite in 90 giorni), il rapporto tra valore e mediana a 90 giorni ha mediana 0,93. Il 20% dei voti sta sotto 0,8 e solo l'1% sopra 1,25: il modello sta sotto le vendite recenti molto più spesso che sopra. Sulle carte vintage lo scarto è più forte: e-Card 0,84, Legendary Collection 0,87.

Ipotesi da provare: con un mercato vintage in salita da settembre, la carta (non il voto) segue troppo piano. La prova §84 lavorava sul singolo voto e per questo non poteva bastare. Prossimo passo: una scheda che registri un criterio a livello di carta o di era (D nuova e § nuovo prima di misurare), e poi chiedere a Oscar il via libera sul tempo di calcolo. Una prova costa circa 5 ore.

- 16/12, 07:21: Oscar ha detto «Per forza». Ho registrato D393 e §85 con tre bracci: C, salto lento per carta; E, era più rapida; D, carta più rapida. La prova gira sul ramo prova-s85, run 49734354335.

- 16/12: il §85 non passa (D399). La velocità del modello non corregge il ritardo: con la carta intera, con l'era più rapida e con la deriva più rapida il rapporto mediano resta 0,92-0,93. Ipotesi da verificare (proposta a Oscar): lo Slabprice stima la copia tipica venduta oggi su eBay, mentre la mediana a 90 giorni mischia mercati e canali che costano di più, come le aste con la commissione del compratore o i prezzi fissi giapponesi. Se è così, i «voti lontani» vanno misurati sullo stesso canale, non corretti nel modello.

## Verifica dell'ipotesi del mercato (16/12, Oscar: «vai prova»)
Fatta sulle vendite fino al 15/12 e sul motore del sito, usando le vendite recenti dei voti con almeno 5 vendite in 90 giorni (8.610 voti), con la regola della revisione: 30 giorni, o le ultime 5.
- **L'ipotesi non regge.** Sugli stessi 7.713 voti, il rapporto tra valore e vendite recenti è 0,929 su tutte le piattaforme e 0,903 su eBay da solo. Le altre piattaforme costano un po' meno di eBay (0,971 sui 2.574 voti che hanno entrambe). Su eBay da solo il 27% dei voti sta sotto 0,8 e i voti oltre il doppio sono 190 (contro 90).
- **Diviso per andamento del mercato** (eBay, mediana degli ultimi 30 giorni contro quella di 60-120 giorni fa, 2.643 voti):

  | Andamento | Voti | Rapporto valore/vendite |
  |---|---|---|
  | Scende più del 15% | 1.064 | 0,986 |
  | Scende dal 5 al 15% | 597 | 0,974 |
  | Fermo (±5%) | 425 | 0,962 |
  | Sale dal 5 al 15% | 277 | 0,933 |
  | Sale più del 15% | 280 | 0,900 |

- **Due cose insieme.** Una parte del divario segue il mercato: quando sale il valore resta indietro. Ma anche con il mercato fermo il valore sta circa 4% sotto le vendite, e quando scende resta comunque sotto. Lo scarto cresce con il prezzo: sui voti fermi va da 0,965 sotto i 100 $ a 0,874 sopra i 10.000 $.
- **Controllo sulle vendite che il motore usa** (eBay, ultimi 30 giorni, 2.761 voti). Il valore sta a 0,97 delle vendite usate, e le vendite usate coincidono con quelle grezze (rapporto 1,00). Le vendite poco credibili sono il 2,3%. Quindi i filtri non spiegano lo scarto.
- **Controllo fuori campione** (fase R del §85, 2,7 milioni di vendite; ogni vendita confrontata con la stima della settimana prima). Lo scarto mediano tra valore e vendita è **1,002** su tutte le vendite e 0,997 su eBay; per trimestre sta tra 0,977 e 1,027, e l'ultimo è 1,018. **Il modello non sta sotto le vendite**: vendita per vendita, il valore è centrato.
- **Conclusione.** Il −7% dei voti con almeno 5 vendite viene da quali voti si guardano, non da un errore del valore. I voti con tante vendite recenti sono spesso quelli il cui prezzo sta salendo (si vende di più quando sale), e si confrontano con le vendite più recenti. Per questo la misura «voti lontani» va letta come segnale di carte in movimento, non come errore. Sul sito quei voti restano «In revisione», come oggi.
- **Prossimo passo (non fatto).** Capire da dove viene quel −4% fisso, senza toccare il modello. Le cause da controllare sono il peso di credibilità delle vendite (pgen), le vendite che il motore scarta (D332), le Best Offer nascoste e la spedizione nei prezzi eBay. Si confronta, carta per carta, la mediana delle vendite che il motore usa con quella delle vendite grezze.

## Verifica (a lavoro chiuso)
