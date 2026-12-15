# Richieste dei visitatori, rifatte (D358)
Stato: in corso (approvata il 3 dicembre 2026, Oscar: "ti confermo tutto")

## Perché
Oscar: "le funzioni di prima facevano un sacco di valutazioni e poi si piantavano, e facevano vedere ancora tra le richieste carte già importate". E dopo il 100% del perimetro le carte nuove entrano solo su richiesta (D358), quindi le richieste diventano la porta d'ingresso.

## Cosa deve fare
- Registro solo delle richieste dei visitatori (`prototype/data/requests_live.json`), separato dalla coda automatica.
- Una richiesta nuova si controlla da sola al giro successivo (oggi ogni 3 ore; ogni ora quando l'orologio passa a ogni ora): fonti, vendite, titoli (soglia D213/D231), senza ricontrollare la coda.
- La pagina Richieste mostra lo stato vero letto al momento (in valutazione, in arrivo, in attesa con il motivo, sul sito), senza aspettare la ricostruzione.
- Le carte pronte entrano una volta al giorno, tutte insieme, con un solo controllo del motore (R1/E2r).
- Quando la carta è sul sito, la richiesta sparisce dalla lista su Cloudflare.
- Dopo il 100% del perimetro la coda automatica legge solo le prime 2.000 posizioni (le carte che ci entrano).

## Cosa non fa
- Non cambia la soglia d'ingresso né il motore.
- Non aggiunge da sola le carte giapponesi finché il loro ingresso resta a mano.

## Finito quando
- [ ] Una richiesta di prova riceve l'esito sulla pagina al giro successivo del lavoro Richieste.
- [x] Una carta già sul sito non compare più tra le richieste aperte, né nell'API (15/12: richiesta di prova per base1-4, mai in lista, contata in "done").
- [ ] Il lavoro Richieste senza novità dura meno di 2 minuti; con novità non ricontrolla la coda automatica. *15/12: senza novità 13–33 secondi nelle ultime 8 corse (una annullata alle 03:41); con novità da vedere con la richiesta di prova di xyp-XY156.*
- [ ] Le carte pronte entrano con un solo controllo del motore al giorno.
- [ ] METHOD e STATUS descrivono il nuovo giro.

## Decisioni da Oscar
- Prese (D358).

## Verifica (a lavoro chiuso)
- 15/12, 07:08 UTC: due richieste di prova dall'API. base1-4 (già sul sito) non compare tra le aperte ed è contata come fatta. xyp-XY156 (Lugia, promo XY) compare "in valutazione" dopo circa un minuto (l'elenco di Cloudflare si aggiorna con un po' di ritardo): l'esito si vede al giro delle 09:41 UTC.
- 15/12, 09:32 UTC: xyp-XY156 è passata a "pronta" (14 vendite PSA in un anno, sopra la soglia D97 di 10): entra con la prossima aggiunta di carte.
