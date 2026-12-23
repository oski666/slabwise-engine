# Guida: aggiornare il repository e vedere l'anteprima sul tuo computer

Questa guida è per Windows. Serve una sola preparazione iniziale; poi ogni modifica si vede con un doppio clic.

## 1. Preparazione (una volta sola)

1. **Git**: scarica e installa *Git for Windows* da git-scm.com (opzioni predefinite). Se sul PC dell'ufficio non puoi installare programmi, usa *GitHub Desktop* (desktop.github.com), che spesso non chiede permessi di amministratore.
2. **Python**: installa Python 3 da python.org; durante l'installazione spunta **"Add python.exe to PATH"**. In alternativa va bene quello del Microsoft Store.
3. **Scarica il repository**. Apri il *Terminale* (o *Prompt dei comandi*) e scrivi:
   ```
   cd %USERPROFILE%\Documents
   git clone https://github.com/oski666/slabwise-engine.git
   cd slabwise-engine
   py -m pip install pillow numpy
   ```
   Con GitHub Desktop: *File → Clone repository → slabwise-engine*, poi apri il terminale nella cartella e scrivi solo l'ultima riga.

Pillow è facoltativo: serve a ritagliare i bordi trasparenti delle pose PNG e a ridurle se sono enormi.

## 2. Vedere l'anteprima

Nella cartella `slabwise-engine` fai **doppio clic su `anteprima.bat`**. Lo script ricostruisce la pagina e la apre nel browser. La pagina è un unico file, `prototype\v7\slabwise.html`: non serve nessun server.

Se preferisci vederla su `localhost` (per esempio dal telefono sulla stessa rete Wi-Fi):
```
py -m http.server 8000
```
poi apri http://localhost:8000/prototype/v7/slabwise.html. Per fermarlo: Ctrl+C nel terminale.

Ogni volta che modifichi un file, rilancia `anteprima.bat` (o ricarica la pagina dopo averlo rilanciato).

## 3. Cambiare il personaggio (solo immagini PNG)

1. Prepara 7 PNG **con lo sfondo trasparente**, una per posa, con questi nomi esatti:

   | File | Quando appare |
   |---|---|
   | `smug.png` | posa normale; grande nella testata |
   | `bliss.png` | contento, quando spiega l'intervallo di valore |
   | `laugh.png` | ride, pagina Settimana |
   | `drool.png` | un affare |
   | `shock.png` | vendita sospetta o falso |
   | `sleep.png` | dorme dopo un po' di inattività |
   | `peek.png` | spunta solo la testa, quando lo zittisci |

   Personaggio intero e centrato, piedi in basso, nessuna scritta. Meglio almeno 800 px di altezza. Margini trasparenti e dimensioni troppo grandi li sistema da solo lo script.
2. Copiale in `prototype\character\slabby\`, **sostituendo** i file con lo stesso nome.
3. (Facoltativo) In `prototype\character\slabby\character.json` cambia i colori del fumetto (`bubble`, `bubble_ink`, `ink`) e il carattere (`font`, un nome di Google Fonts).
4. Doppio clic su `anteprima.bat`.

Basta anche cambiare una posa sola: le altre restano quelle di prima. Se una posa manca del tutto, lo script si ferma e dice quale file aggiungere.

Oltre alle 7 pose obbligatorie ce ne sono 7 facoltative per i dispetti di Slabby (`run`, `cling`, `sit`, `tongue`, `wave`, `peek_top`, `peek_side`). La pagina **Pose del personaggio** (link in fondo all'anteprima, oppure `slabwise.html#pose`) mostra ogni posa, dove appare e quale file la sostituisce finché manca.

## 4. Salvare le modifiche su GitHub

Dal terminale, nella cartella del repository:
```
git pull
git add -A
git commit -m "Descrivi cosa hai cambiato"
git push
```
Con GitHub Desktop: scrivi una descrizione in basso a sinistra, *Commit to main*, poi *Push origin*.

Prima di lavorare fai sempre `git pull` (o *Fetch origin* in GitHub Desktop), così prendi anche le modifiche fatte da me.

## 5. Problemi frequenti

| Messaggio | Cosa fare |
|---|---|
| Lettere strane al posto di accenti o giapponese | Rilancia `anteprima.bat` dopo `git pull`: la pagina ora dichiara la codifica UTF-8 (prima il browser la leggeva come testo Windows) |
| `'py' non è riconosciuto…` | Python non è nel PATH: reinstallalo spuntando "Add python.exe to PATH", oppure usa `python` al posto di `py`. |
| `manca la posa 'peek'…` | Manca un file: aggiungi `peek.png` nella cartella del personaggio. |
| La pagina si apre ma il personaggio ha un riquadro bianco | La PNG non ha lo sfondo trasparente: riesportala con la trasparenza. |
| Il personaggio ha un contorno chiaro attorno | Serve Pillow (`py -m pip install pillow numpy`): lo script toglie da solo l'alone lasciato dallo sfondo chiaro. Se resta, la scontornatura ha lasciato più di qualche pixel di sfondo: rifalla un po' più stretta. |
| `git push` rifiutato | Fai prima `git pull`, poi di nuovo `git push`. |
| Lo script `.bat` è bloccato dal PC aziendale | Apri il terminale nella cartella e scrivi `py prototype\v7\build.py`, poi apri `prototype\v7\slabwise.html` con il browser. |

I dati veri del sito sono in `prototype\data\real.json`: li aggiorno io quando raccolgo nuove vendite. Il motore (stime, backtest) non serve per l'anteprima.

## Preparare la lista del lunedì (D312, D345, D402)

Su Windows servono Git, Python 3 con il comando py e due copie Git affiancate,
slabwise-engine e slabwise-data. Usare il ramo di prova nel primo progetto,
la copia aggiornata di main nel secondo. Serve lettura già configurata su entrambi
gli origin. Un archivio ZIP non contiene le informazioni necessarie per verificare i file.

Aprire prepara-storico.bat oppure eseguire dalla radice del motore
`python scripts/prepare_history.py`. Il controllo legge i riferimenti remoti,
senza aggiornare i checkout. Se il riferimento del motore manca in locale,
aggiornare i riferimenti con git fetch origin e ricontrollare il catalogo.
Non scartare modifiche locali per sbloccare un controllo.

- Se non manca nulla, non viene prodotta una lista.
- Le carte senza ID vengono elencate a parte. La lista include quelle collegate.
- Se il controllo fallisce, non usare liste di giri precedenti.
- Altrimenti usare soltanto il percorso temporaneo stampato a fine controllo.
  Il formato di todo.json è quello di D402. La lista contiene dati privati.

La verifica riguarda il catalogo inglese e le giapponesi attive, senza varianti
con barra. Come in D402, basta una riga di archivio per considerare una carta
presente. Non misura la completezza dello storico della singola carta.
Il controllo legge la base, gli anni 2024–2026 e i successivi file tracciati.
Il comando diretto hist_todo.py verifica solo HEAD locale e richiede un nome
di uscita nuovo. Usare il comando completo per il confronto con main.

La preparazione termina prima della raccolta nel browser personale.
Non modifica l'archivio, non pubblica, non pianifica attività sul PC.

## Verifica delle vendite prima dell'importazione

Usare la lista privata del giro e il file JSON delle vendite di quello stesso giro.
Da Windows, nella cartella del motore, eseguire ad esempio

```bat
verifica-storico.bat "C:\Temp\todo.json" "C:\Temp\vendite.json"
```

Da terminale è equivalente a
`python scripts/preview_history.py TODO.json VENDITE.json --data ../slabwise-data`.
Il programma confronta le carte con la lista, verifica i file privati rispetto
al commit locale e ricostruisce solo in una cartella temporanea. Prima della
verifica aggiornare i riferimenti come per la preparazione del giro.
Servono spazio temporaneo per le copie e accesso in lettura al progetto privato.

Una carta estranea alla lista o due versioni discordanti della stessa vendita
bloccano la verifica. L'identità usa carta, voto e ID vendita. Per le righe pokedata con piattaforma unknown e ID vuoto si confronta la riga intera. Le copie identiche
si contano una volta. Una carta o un voto senza righe è un avviso da confrontare
con l'esito della lettura nel browser. Zero vendite è possibile. La presenza di
righe non certifica che tutte le pagine siano state acquisite.

### Manutenzione dell'importatore

L'opzione --dry-run del comando di importazione simula la fusione senza controllare
la lista del giro o il commit Git. Per il lunedì preferire la verifica completa sopra.
Il comando di importazione senza questa opzione scrive sul disco e resta separato.
Non avviare altre scritture o letture di produzione durante la sostituzione dei file.
Il lettore richiede un archivio non vuoto e JSON completo. L'importazione richiede
voti interi da 7 a 10, data valida e prezzo intero positivo in centesimi.
Prima dell'uso su dati reali verificare i formati del file esportato.

Durante la scrittura .history-merge contiene copie temporanee e backup locali.
Un errore di sostituzione avvia il ripristino dei file già sostituiti.
Una caduta di corrente o un errore durante il ripristino richiedono verifica manuale.
Se resta la cartella, sospendere le scritture, confrontare i file con backup e
commit di partenza e conservare la cartella finché il recupero non è verificato.
Non aggiungerla al repository. Il blocco protegge solo da altri avvii dello stesso importatore.

## Controllo privato delle stampe (D407)

Prima modalità, archivio grezzo. Con le due copie Git affiancate e i dati privati
aggiornati, aprire controlla-archivio.bat nella copia del motore oppure eseguire
`python scripts/scan_print_archive.py ../slabwise-data`. Il programma legge i file
annuali locali, controlla il commit locale e scrive counts.json e checks.jsonl
in una nuova cartella temporanea privata. Non contatta il sito. Il controllo grezzo
precede il registro delle decisioni, esclude righe sospese o già marcate dalla fonte e
può comprendere vendite che il motore non usa. Non sommare questi casi a quelli del CSV.

Seconda modalità, ingresso del motore. Trascinare sales_all.csv su verifica-stampe.bat
oppure usare `python scripts/review_prints.py sales_all.csv controlli.jsonl`.
Il file di destinazione deve essere nuovo. Scartare l'uscita se il comando fallisce.
Le righe già escluse o confermate non sono riaperte. Il CSV ordinario non contiene
i ricalcoli individuali, quindi without_one resta nullo.

I segnali number_suffix, deck_species e other_species indicano
rispettivamente numero completo, soggetto del mazzo e nome da controllare.
La presenza del nome di un'altra carta non dimostra l'errore. Verificare foto, etichetta
e dati della vendita prima di una decisione. Non pubblicare gli elenchi.
