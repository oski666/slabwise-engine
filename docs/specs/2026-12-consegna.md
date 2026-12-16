# Consegna delle esportazioni dal browser senza passare dal PC
Stato: in corso (approvata il 6 dicembre 2026, Oscar: "direi tutto uguale, e va bene la tua proposta senza chiave"; D368)

## Perché
Le letture fatte nel browser integrato di Oscar (GemRate ogni domenica, storici tcgcharts ogni lunedì, D189, D312, D335) finiscono in IndexedDB e arrivano alla sessione solo come file scaricato in Downloads. Il 6 dicembre lo scaricamento è rimasto fermo sulla finestra «Salva» dell'app, che la sessione non vede: Oscar ha dovuto salvare a mano. Oscar: "non c'è un modo per copiare i dati da qualche parte e far sì che tu ne abbia accesso senza questa macchinosità? … dei file fisici sul mio pc poi non te ne fai nulla".

## Cosa deve fare
- Un indirizzo nostro su Cloudflare Pages, `functions/api/consegna/[sha]/[n].js`, con il binding KV `REQUESTS` che c'è già.
  - **POST** dalla pagina della lettura: corpo gzip a `/api/consegna/<impronta>/<pezzo>?name=<gemcards|gemtrend|hist>&total=<pezzi>`, dove l'impronta è lo SHA-256 del file gzip intero; tutto nell'indirizzo, così il browser non chiede un permesso preliminare (CORS). La funzione controlla forma e dimensioni; l'impronta del file intero la controlla la sessione al ritiro. Al massimo 20 MB per pezzo: i file più grandi (storici) vanno in più pezzi numerati con la stessa impronta. Scadenza 24 ore. Al massimo 60 pezzi per file e 80 scritture al giorno per connessione. CORS solo per le origini di gemrate.com e tcgcharts.
  - **GET** `/api/consegna/<impronta>/<pezzo>`: restituisce il pezzo; la sessione lo cancella (**DELETE**) solo dopo aver controllato l'impronta del file intero, così un ritiro interrotto si può ripetere. Senza l'impronta esatta non si legge nulla e non esiste un elenco. Un pezzo già consegnato non si sostituisce.
- Uno snippet comune in `scripts/browser/consegna.js`: comprime l'esportazione di IndexedDB, la divide in pezzi, calcola l'impronta, spedisce ogni pezzo e restituisce alla sessione solo l'impronta, il numero di pezzi e le dimensioni. Gli script `gemrate_cards.js`, `gemrate_trend.js` e `tc_history.js` lo usano al posto dello scaricamento (che resta come riserva).
- `scripts/consegna_ritira.py`, lanciato dalla sessione: scarica i pezzi, li riunisce, controlla l'impronta e scrive il file dove lo vogliono i passi successivi. Se l'impronta non coincide si ferma senza scrivere nulla.
- L'attività programmata della domenica (e quella del lunedì) usa la consegna. Se la consegna fallisce, ripiega sullo scaricamento e avvisa Oscar.
- `docs/DATA_SOURCES.md` annota il passaggio per Cloudflare. METHOD e STATUS descrivono il nuovo giro.

## Cosa non fa
- Nessuna chiave o token nella pagina di gemrate.com o di tcgcharts: la garanzia sta nell'impronta letta dalla sessione direttamente nella pagina.
- Non cambia il ritmo delle letture (una richiesta ogni 5 s per GemRate, D321 per tcgcharts) né cosa si legge.
- Non pubblica nulla sul sito e non nomina la fonte (D108): l'indirizzo non è collegato da nessuna pagina e i dati restano al massimo 24 ore.
- Nessuna spesa: KV gratuito (1 GB, 1.000 scritture al giorno; una lettura GemRate sono 2 pezzi, uno storico fino a circa 20).

## Finito quando
- [x] Dalla scheda gemrate.com del browser integrato una POST verso slabwise.pages.dev passa (CSP e CORS): da provare per prima cosa, perché se il sito la blocca la scheda va rivista.
- [x] Una lettura GemRate di prova arriva nella sessione con l'impronta uguale a quella letta nella pagina, senza file in Downloads.
- [x] Un file con impronta sbagliata viene rifiutato dalla sessione; un pezzo ritirato e cancellato non si legge più; dopo 24 ore non c'è più. *Le prime due provate il 15/12. La scadenza il 16/12 alle 09:01 UTC: il pezzo di prova (impronta `abab…ab`, pezzo 0), spedito il 15/12 alle 08:30 UTC, dà 404.*
- [ ] Uno storico tcgcharts di oltre 100 MB arriva in pezzi e si riunisce uguale.
- [x] Test per la funzione e per `consegna_ritira.py`; `python -m pytest -q tests` passa.
- [ ] La lettura di domenica 13 dicembre gira da sola dall'inizio al commit, senza interventi di Oscar.

## Decisioni da Oscar
- Prese il 6 dicembre (D368): ritiro senza chiave, protetto dall'impronta; la consegna vale da subito sia per GemRate sia per gli storici del lunedì.

## Verifica (a lavoro chiuso)

Provvisoria, 6 dicembre sera (sito pubblicato con il commit aca76a5):
- Dal vivo, dalla sessione: un file di prova spedito con origine gemrate.com riceve `access-control-allow-origin: https://www.gemrate.com`; una seconda spedizione dello stesso pezzo non lo sostituisce (`already`); un nome non previsto è rifiutato (400); il ritiro scrive il file uguale e poi il pezzo non si legge più (404); un'impronta inventata non trova nulla e il ritiro esce con errore senza scrivere.
- File grande: 60 MB di prova (32,5 MB compressi) in due pezzi da 20 MB, ritirati in 3 secondi e riuniti identici (stessa impronta). Lo storico vero di oltre 100 MB resta da vedere al primo lunedì.
- Test: 68 passati in locale e su GitHub (dopo 74a6fb1: il primo giro su GitHub falliva perché il ritiro usava `requests`, che lì non c'è).
- 8 dicembre, storici del lunedì: dalla scheda tcgcharts del browser integrato la spedizione verso slabwise.pages.dev passa (CSP e CORS di tcgcharts); 214.080 vendite, 75 MB di JSON, 4,6 MB gzip in un pezzo, ritirate con l'impronta uguale e unite all'archivio senza file nei Download. Il caso di oltre 100 MB in più pezzi resta da vedere con uno storico grande.
- Da provare: la spedizione dalla scheda gemrate.com vera (CSP del sito) e la lettura completa di domenica 13; la scadenza delle 24 ore la gestisce Cloudflare e si vede solo dopo un giorno.

14 dicembre, lettura GemRate settimanale (attività programmata, partita lunedì 14 alle 09:09 UTC invece di domenica 13):
- Spedizione dalla scheda gemrate.com vera: passa (CSP e CORS del sito). Carte: 180 set, 52.951 righe, 31,4 MB di JSON, 5,0 MB gzip in un pezzo; andamento per set: 180 set, 7,4 MB di JSON, 1,9 MB gzip in un pezzo. Entrambi ritirati con l'impronta uguale, nessun file nei Download, nessun intervento di Oscar; commit 314d575 in slabwise-data.
- Le popolazioni per carta di quel giorno erano già nel database della scheda (lettura delle 09:02 UTC, commit 49fd239 di sets.json da un'altra sessione): questo giro le ha consegnate e unite senza rileggerle. L'andamento per set è stato riletto da capo.
- Resta aperto l'ultimo punto: domenica 13 l'attività non è partita alla sua ora, quindi un giro di domenica completo da solo, dalla prima richiesta al commit, è ancora da vedere (domenica 20).
- 15/12, dal vivo: un pezzo spedito con un'impronta che non è la sua viene rifiutato da `consegna_ritira.py`, che si ferma senza scrivere niente ("hash mismatch … nothing written"). Il pezzo della lettura GemRate del 14/12, ritirato e cancellato, risponde 404. La lettura di domenica 13 non è partita da sola: è stata fatta lunedì 14 alle 10:10, dalla sessione, con la consegna, senza file in Downloads.
