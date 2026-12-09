# Slabpartners: i negozi italiani che alimentano il database
Stato: approvata in parte (9 dicembre 2026); la validazione delle vendite è da decidere con Oscar prima del codice. Niente codice finché la sezione "Validazione" non è approvata; si parte dopo la beta creator (14/12).

## Perché
Oscar, 9/12, dopo lo studio di Renaiss Index (i negozi mandano le loro vendite all'indice e in cambio hanno visibilità e strumenti): "partner dei negozi possiamo farlo per l'Italia, è interessantissimo… una sezione dedicata a loro dove registrano le loro vendite e alimentano il database". Le vendite al banco e nelle fiere italiane oggi non le vede nessuno: sarebbero dati nostri, che nessun concorrente ha.

## Decisioni prese (Oscar, 9/12/2026)
- Nome della sezione: **Slabpartners**.
- **Eccezione al D108 per i partner**: il nome del negozio compare sulle vendite che ha mandato e sulla pagina Slabpartners. Per tutte le altre fonti il D108 resta.
- Le vendite dei negozi **vanno provate**: entrano nei valori solo se passano la validazione (sotto) e una prova registrata (P12).

## Cosa deve fare
- **Accesso**: codice personale per ogni negozio, come i creator (D317): niente account e niente password.
- **Area del negozio** (`#slabpartners/area`): registra una vendita con carta (ricerca nel catalogo), **numero cert PSA (obbligatorio)**, voto, prezzo in euro, data, canale (banco, online, fiera) e le prove della validazione. Mostra le vendite inviate con il loro stato: in controllo, dichiarata, verificata, nel valore, scartata con il motivo.
- **Pagina pubblica Slabpartners** (`#slabpartners`): elenco dei partner con nome, città, bollino e numero di vendite verificate; come diventare partner.
- **Fiducia che cresce** (idea di Renaiss): un negozio nuovo pesa la metà e arriva al peso pieno dopo 90 giorni di vendite pulite. Un negozio con vendite scartate torna indietro.
- **Tetto**: un negozio non fa mai più di un terzo delle vendite di un voto in 13 settimane.
- **Cambio**: da euro a dollari al cambio BCE del giorno della vendita, come lo yen (D280).
- **Cosa ricevono i negozi**: pagina Slabpartners e bollino; il loro nome sulle vendite che hanno mandato; un riepilogo mensile del mercato delle carte che vendono; avvisi sullo Slabprice delle carte che hanno in vetrina.
- **Pilota**: 3–5 negozi scelti da Oscar, dopo la partenza della beta creator (14/12).

## Validazione (proposta, da approvare)
Ogni vendita passa da tre livelli. Il sito mostra il livello.

**1 · Controlli automatici (tutte le vendite)**
- Il cert esiste e corrisponde a carta e voto. Si verifica con l'API pubblica di PSA per i cert (da controllare: termini e limite di chiamate) o con la pagina pubblica del cert; nel frattempo con il nostro archivio (`/api/cert`).
- Il cert non è già nel nostro archivio con un'altra carta o un altro voto.
- Lo stesso cert non risulta venduto altrove negli stessi giorni.
- Niente date future, niente vendite più vecchie di 90 giorni.
- Prezzo fuori dallo SlabRange della carta → la vendita va nella revisione delle sospette (D274), come quelle eBay.

**2 · Dichiarata (cert + foto)**
- Foto del fronte e del retro dello slab al momento della vendita, con il cert leggibile. Le foto restano private, non vanno sul sito.
- Basta per comparire nell'area del negozio, **non** per entrare nei valori.

**3 · Verificata (una prova del pagamento)**. Una delle due:
- **conferma del compratore**: il negozio dà al compratore un QR o un link; il compratore conferma carta e prezzo con un clic, senza registrarsi e senza lasciare dati personali;
- **ricevuta**: scontrino, fattura o schermata del pagamento con importo e data, con i dati del compratore coperti. Nei primi 90 giorni di un negozio si controllano tutte, poi una a caso su cinque.

**Cosa entra nei valori**
- Solo le vendite **verificate**, con il peso del negozio (0,5 → 1 in 90 giorni) e il tetto di un terzo.

**Controlli che continuano nel tempo**
- Lo stesso cert rivenduto dallo stesso negozio, o in giro fra pochi negozi, a prezzi in salita → si ferma il negozio e si controlla. È il segnale di vendite fatte per alzare i prezzi.
- Se uno slab venduto da un partner ricompare su eBay entro 30 giorni a un prezzo molto diverso → controllo.

**Prova (da registrare nel protocollo prima di contare le vendite, P12)**
- A pilota avviato, quando ci sono almeno 100 vendite verificate: lo scarto mediano dallo Slabprice delle vendite dei partner non deve essere peggiore di quello delle vendite eBay della stessa era e dello stesso voto.
- Inoltre, aggiungere le vendite dei partner non deve peggiorare l'errore del motore sulle vendite successive.

## Cosa non fa
- Niente carte non gradate (raw) e, per ora, niente enti diversi da PSA.
- Non raccoglie dati di chi compra: solo carta, cert, voto, prezzo, data e canale, più le prove, che restano private.
- Non vende né compra niente per conto dei negozi.

## Finito quando
- [ ] Un negozio di prova registra una vendita con il suo codice e la vede nel suo stato.
- [ ] Un cert già visto con un'altra carta o un altro voto viene scartato con il motivo.
- [ ] Una conferma del compratore di prova porta la vendita a "verificata".
- [ ] Le vendite dei partner passano dai controlli delle sospette (D274) e dal registro delle eccezioni (D275).
- [ ] Prova registrata e superata prima che una vendita di un partner entri in un valore.
- [ ] Pagina Slabpartners con i partner del pilota; termini per i partner scritti (dati concessi a Slabwise, vendite vere, foto e ricevute private, cancellazione su richiesta).

## Decisioni ancora da Oscar
1. **La validazione**: va bene così? In particolare: nei valori solo le vendite "verificate", oppure anche le "dichiarate" con meno peso?
2. **Il bollino** dei partner: lo disegni tu?
3. **Quali negozi** nel pilota.
4. **Cosa è gratis e cosa a pagamento**: gratis per i primi, come il "Pioneer" di Renaiss?

## Verifica (a lavoro chiuso)
