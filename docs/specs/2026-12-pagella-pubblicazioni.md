# Pagella delle pubblicazioni (D406)
Stato: approvata il 21/12/2026, verifica isolata. Attivazione in produzione separata.

## Perché
Un prezzo e la relativa fascia si giudicano sulla versione disponibile prima della vendita.
Il 21/12 due versioni settimanali hanno occupato lo stesso percorso. Entrambe restano nella cronologia.

## Cosa deve fare
Separare valori e conferme di pubblicazione. Conservare il primo riferimento di settimana.
Verificare il contenuto della pagina, la stampa, il voto e l'orario. Contare le ambiguità.

## Cosa non fa
Nessun cambiamento ai prezzi, alla fascia P, ai parametri o ai sigilli preesistenti.
La pagella parametrica rimane distinta. Nessuna attribuzione retroattiva inventata.

## Finito quando
- [x] Due build nella stessa settimana preservano il primo riferimento.
- [x] Una build fallita non diventa un evento valido.
- [x] Prezzo e fascia coincidono al centesimo con la pagina per tutte le righe eleggibili.
- [x] Ripristino, doppio invio, data incerta e assenza di versione sono tracciabili.
- [x] Ogni vendita valutata rimanda a una versione precedente verificabile.

## Decisioni da Oscar
Prima del passaggio in produzione concordare attivazione, conservazione e collegamento ai due workflow.

## Verifica isolata del 21/12/2026
Pagina con 16.253 coppie stampa/voto attive. Prezzo e due estremi coincidono al centesimo
in tutte le righe. 15.342 con vendite proprie, 911 conservate ma escluse dal confronto.
Impronta del pacchetto estratto (schema 1, metodo sconosciuto sulla pagina precedente):
`6c39919f0920e40b405ed46390d04779336f2e4bec02d0331ebd0bf46c1bc22a`.
300 confronti della funzione di fascia prima e dopo l'aggiunta del metodo, estremi identici
nei tre percorsi. Eventi e vendite di prova simulati. Nessuna misura di accuratezza storica.

## Come ripetere la prova
Dalla radice del progetto, in una cartella privata esterna al progetto indicata da DIR:

```sh
python scripts/publication_ledger.py "$DIR/registro.sqlite" record "$DIR/ricevuta.json" "$DIR/index.html"
python scripts/publication_ledger.py "$DIR/registro.sqlite" compare "$DIR/vendite.jsonl" "$DIR/esiti.jsonl"
```

Per ogni pubblicazione usare una ricevuta attendibile con deployment (ID univoco),
at (istante effettivo ISO con fuso), source (Sito o Occasioni), revision (commit),
status (confirmed) e page_sha256 (SHA-256 dei byte HTML UTF-8). In caso di pubblicazione
certa ma pagina non verificabile inserire una ricevuta gap senza pagina. Un tentativo
failed non cambia la versione attiva. Inviare in sequenza temporale. Il riferimento
settimanale è il primo evento confermato registrato nella settimana ISO UTC.
La tabella weeks protegge solo il registro parallelo. I vecchi sigilli restano invariati.

Vendite già filtrate e deduplicate, una per riga, con item_id, card, grade, price_usd,
sold_at (ISO con fuso) e precision (instant solo se l'ora effettiva è nota).
Orari incerti o simultanei e buchi dichiarati restano separati. Importi in uscita in
centesimi USD. Usare un nuovo file di uscita e scartarlo in caso di errore.

Prima dell'attivazione verificare completezza delle ricevute per entrambi i percorsi,
persistenza del registro fra esecuzioni, blocco delle sovrascritture dei sigilli sul ramo
aggiornato e ricostruzione delle cache che dipendono dallo script di generazione.
Una pubblicazione mancante e non segnalata potrebbe far attribuire vendite alla versione precedente.
