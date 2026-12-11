# Pulsante "Segnala un problema" e tolleranza nei panieri degli indici
Stato: approvata (Oscar, 9 dicembre 2026); parte A in corso (9/12), parte B registrata (§78, BACKTEST_PROTOCOL), si misura a catalogo completo (D340)

## Perché
Oscar, 9/12, sullo studio di Renaiss Index e Samurai Sword Tokyo: "la tolleranza del paniere negli indici e i pulsanti di segnalazione mi sembrano da fare abbastanza celermente… abbiamo spunti interessanti per i nostri indici, studiamoli bene senza creare conflitti".

## Decisioni prese (Oscar, 9/12/2026)
- Segnalazioni **prima della beta** (congelamento venerdì 11/12, partenza lunedì 14/12).
- Tolleranza nei panieri: si registra ora la prova §78 e si fa con le altre prove sugli indici a catalogo completo (D340).
- Pesi secondo il valore scambiato, con un tetto: **non si fanno** (non servono e andrebbero contro il P16).

## A · Pulsante "Segnala un problema"
### Cosa deve fare
- Sulla pagina della carta: un pulsante accanto alle vendite e uno accanto allo Slabprice.
- Scelte: vendita di un'altra carta o di un altro voto, prezzo strano, immagine o nome sbagliato, altro. Si può aggiungere un testo breve (al massimo 300 caratteri) e indicare la vendita dalla lista.
- `POST /api/segnala` (Cloudflare Pages Function), salvato nella KV delle richieste con il prefisso `seg:`: id della carta, voto, id della vendita se c'è, tipo, testo, data. Limite di invii con `lib/cf_limit.js`; nessun indirizzo IP salvato.
- Un lavoro giornaliero (va bene dentro un lavoro che già gira, purché abbia il suo tempo, D314) porta le segnalazioni nella revisione delle vendite sospette (issue del repository privato, D275, `scripts/suspects_issue.py`), con la carta, la vendita e il link all'annuncio. Poi le cancella dalla KV.
- Claude chiude da sé i casi evidenti e lascia a Oscar quelli dubbi.
- Il visitatore vede "Grazie, la controlliamo". La pagina non nomina le fonti (D108). Testi con le parole del sito (DESIGN), in italiano e in inglese come il resto della pagina.
### Cosa non fa
- Una segnalazione non toglie niente dal calcolo: esce solo una vendita che Oscar o la regola del D274 escludono (P8).
### Finito quando
- [x] Una segnalazione di prova arriva nella issue della revisione entro un giorno, e poi sparisce dalla KV.
- [x] Il limite blocca più di 10 segnalazioni all'ora dallo stesso visitatore.
- [ ] Funziona su telefono e computer (lavoro `controllo`).
- [ ] `python -m pytest -q tests` verde; METHOD e STATUS dicono dove arrivano le segnalazioni.

## B · Tolleranza nei panieri (prova §78)
Oggi (METHOD §4b) a ogni ribilanciamento, ogni 13 settimane, il paniere si rifà da zero con le N voci più scambiate. Una voce al limite entra ed esce di continuo, e ogni cambio sposta l'indice per motivi di paniere e non di prezzo.

Variante T (come Renaiss e gli indici di borsa):
- una voce già nel paniere resta finché ha almeno 6 vendite credibili ed è entro la posizione 1,5 × N;
- i posti liberi vanno alle voci più scambiate fuori dal paniere.

Vale per tutti gli indici (era, Giappone, SlabDex a quote, set, voto, Pokémon). Criteri in BACKTEST_PROTOCOL §78.

## C · Altri spunti per gli indici, controllati contro le regole
| Spunto | Da chi | Conflitto? | Strada |
|---|---|---|---|
| Cambio dello yen al giorno della vendita | Renaiss | no: lo facciamo già (D280) | nulla |
| Serie sigillate, correzioni come versioni nuove | Renaiss, Samurai | no: OpenTimestamps (D105) | nulla |
| Concatenamento al posto del divisore | Renaiss | no: già così | nulla |
| "Quota del paniere con prezzo fresco" sotto ogni indice | Samurai | no, è solo presentazione (P16, copertura) | dopo la beta |
| Ampiezza: quante salgono, quante sono ferme, quante scendono | Renaiss | no, presentazione; va nella revisione dello Slab-Meter | dopo la beta |
| Heatmap del Market Cap | Renaiss | no, presentazione | dopo la beta |
| Peso pieno subito per le uscite nuove (90 giorni) | Samurai | in linea con l'"entrata rapida da provare" (D265) | da registrare come variante nel giro a catalogo completo |
| Pesi secondo il valore scambiato, con un tetto | Renaiss, Samurai | sì, P16 | **scartato da Oscar (9/12)** |
| Chiusura giornaliera a ora fissa | Renaiss | sì: il motore è settimanale (D323) | no |
| Mediana, media e media pesata pubblicate insieme | Renaiss | sì: il valore viene dal modello | no |
| Fiducia secondo le vendite degli ultimi 7 giorni | Renaiss | le nostre fasce esistono già (D47) | no |

## Verifica (a lavoro chiuso)
- 10/12 07:00: pulsante online, `POST /api/segnala` risponde `{"ok":true}`. Il lavoro `segnalazioni` del Controllo del sito delle 03:03 UTC gira, ma il token Cloudflare dei lavori non può leggere la KV (401): serve il permesso "Workers KV Storage" (Oscar). Il limite non teneva (11 su 11 passate: la KV tiene in memoria per un minuto le letture): il contatore diventa una chiave per segnalazione contata con l'elenco della KV; da riprovare dopo il prossimo Sito. Le 11 segnalazioni di prova arriveranno nella prima issue.
- 10/12 21:18: limite provato dal PC di Oscar (browser integrato): 11ª e 12ª segnalazione → 429. Dal nostro ambiente non si può provare (indirizzi d'uscita diversi a ogni richiesta).
- 11/12 08:45: aggiunto il permesso "Workers KV Storage: Edit" alla chiave Cloudflare dei lavori (con l'ok di Oscar). Il token dei lavori non può aprire issue nel repository privato (403): le segnalazioni vanno in `data/raw/eccezioni/segnalazioni.json` del repository privato e la issue la apre la sessione (`scripts/segnalazioni.py --from …`). Prova: 32 segnalazioni di prova lette dalla KV, cancellate, salvate e portate nella issue #4 del repository privato, chiusa da Claude perché tutte di prova.
