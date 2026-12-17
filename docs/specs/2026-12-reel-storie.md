# Reel Studio che propone i contenuti
Stato: fatta (17 dicembre 2026); resta la prova di Oscar e dei creator

## Perché
Oscar, 4/12, dopo un video verticale giapponese (linea del tempo, un set per schermata, prezzi in grande, classifica finale): "il lavoro grosso non è copiare il tizio, ma prendere spunto e fare MOLTI contenuti di questo tipo... il reel studio deve essere abbastanza intelligente da proporci varie soluzioni a seconda di quello che vogliamo pubblicare". Oggi lo studio fa un reel alla volta, scelto a mano, e si esporta registrando lo schermo.

## Cosa deve fare
Tre pezzi, che insieme fanno da "regia":

1. **Le idee le prepara il motore, ogni giorno.** Nella costruzione del sito un modulo nuovo (`slabwise/reel_ideas.py`) scrive in real.json un catalogo di idee pronte: ognuna ha un formato, un soggetto (carta, Pokémon, set, era, mercato), la scaletta delle scene con i dati già calcolati, 2–3 ganci alternativi, didascalia e copione, e un punteggio. Il punteggio sale con quanto è sorprendente (salti, record, distanze), quanto è fresco (dati della settimana), quanto è solido (vendite, SlabRange stretto) e scende se ci sono voci in Allerta prezzo o vendite da confermare (che restano fuori o portano l'avviso, METHOD 8c). Centinaia di idee al giorno, non una.
2. **I formati sono combinazioni di scene, non video fatti a mano.** Lo studio ha una libreria di scene riusabili (quelle di oggi più: linea del tempo, tris di slab, classifica a scalare, testa a testa, mappa dei voti, contatore del Market Cap). Un formato è una scaletta di scene: un formato nuovo è una riga di configurazione, non un video da programmare. Formati iniziali: storia di un'era, storia di un Pokémon, top 10 a scalare, testa a testa (due carte o due Pokémon), giapponese contro inglese, il salto di voto (quanto vale il 10 sul 9), la carta della settimana, Market Cap in gara, "quanto vale il tuo…".
3. **Lo studio chiede "cosa vuoi pubblicare?" e propone.** In alto una ricerca come quella del sito (carta, Pokémon, set, era) e pochi filtri: tono (notizia, curiosità, classifica, confronto), durata (15/30/45 s), lingua delle carte. Lo studio mostra le 5–10 idee migliori per quella richiesta, con anteprima, e una "sorpresa" se non chiedi niente. Scegli, cambi gancio con un clic, scarichi il video (pulsante "Scarica video" su computer; su telefono la registrazione schermo di oggi) e copi didascalia e copione. Le idee già scaricate da quel creator scendono in fondo, così non escono sempre le stesse.

**Formati dalle nostre analisi** (Oscar, 4/12: "non solo reel generici su prezzi, ma anche quanto è difficile prendere 10 e tutte quelle cose che abbiamo già visto"). Usano solo numeri già calcolati per il sito, ognuno con la sua regola di METHOD:
- *Quanto è difficile fare 10*: Gem Rate della carta contro quello del suo set (D211), con il prezzo del 9 e del 10 accanto ("1 su N prende 10, e il 10 vale X volte il 9").
- *Le più difficili da gradare*: classifica a scalare per Gem Rate più basso in un set, un'era o un Pokémon; solo carte con almeno 300 slab PSA (soglia fissata qui, prima di vedere i risultati).
- *PSA dà più 10 di prima?*: la quota di PSA 10 per era di oggi contro un anno fa e il primo periodo (D334).
- *Gemma nascosta*: carte che valgono meno di quanto direbbe la loro rarità in PSA 10 (D209).
- *Più copie, che succede al prezzo?*: offerta contro prezzo dalle letture settimanali delle popolazioni e i nuovi PSA 10 della settimana (Slabvalve, copie nuove; D309).
- *Tre carte fanno il set*: la concentrazione, quota del valore delle prime 3 carte di un set o di un Pokémon (D359).
- In più le storie della settimana che esistono già (D347: giapponese contro inglese, il PSA 10 per era, offerta contro prezzo, il salto e la caduta, nuovo massimo storico) diventano idee del motore con il loro formato.

Dati in più: le date di uscita dei set (`data/set_dates.json`, set inglesi e giapponesi del catalogo, registrata in DATA_SOURCES) per le linee del tempo.

## Cosa non fa
- Non scrive testi con un'intelligenza artificiale a pagamento (P19): i ganci sono varianti scritte da noi e riempite con i dati; si può valutare dopo la beta.
- Non genera voce né musica; non pubblica da solo sui social.
- Non tocca motore, indici, SlabRange, Slabvalve; i numeri dei video sono quelli delle pagine (nessun calcolo nello studio).

## Finito quando
- [x] Il motore scrive ogni giorno almeno 200 idee su almeno 6 formati, di cui almeno 3 dei formati dalle nostre analisi, con punteggio, ganci, didascalia e copione. *17/12: 1.512 idee su 18 formati, tra cui Gem Rate, le più difficili, la gemma nascosta, la concentrazione e la quota di PSA 10.*
- [x] Ogni prezzo di ogni idea, convertito, è lo Slabprice della pagina della carta (controllo automatico su tutte le idee). *17/12: `reel_ideas.price_mismatches` su 4.615 prezzi, 0 diversi.*
- [x] Nello studio: per "Charizard", "Base Set", "Vintage giapponese" e senza richiesta escono almeno 5 idee diverse, con anteprima. *17/12, prova automatica sullo studio costruito: 10 idee diverse per ciascuna richiesta (anche «Pikachu» e «Classica»); scelta un'idea, l'anteprima parte sulla tela. Corretto un errore della pagina all'avvio (immagine senza scheda).*
- [x] Ogni formato si scarica come video di 15–45 secondi su Chrome desktop. *17/12: 991 idee su 1.512 duravano meno di 15 s (le scene sommate facevano 10-14 s). Ora la pagina allunga le scene di un'idea corta fino a 15 s e accorcia quelle oltre i 45. «Scarica video» provato su Chrome vero: Charizard («Storia di un Pokémon») 18,9 s in MP4; «Quanto vale il tuo…» 15,3 s, prima erano 11.*
- [x] Nessuna voce in Allerta prezzo senza avviso; nessun nome di fonte; le carte col loro nome, senza "giapponese" né "(Unlimited)" (D362). *17/12, controllato su tutte le idee:*
  - *nessun prezzo e nessuna scena di un voto in allerta senza avviso;*
  - *nessun nome di fonte;*
  - *«(Unlimited)» compariva in 7 idee «giapponese contro inglese» (storie D347, che usavano il nome grezzo): corretto in `stories.py` con il nome della carta;*
  - *«giapponese» resta solo nei testi del confronto, non nei nomi delle carte.*
- [x] METHOD (come nascono e si ordinano le idee), DATA_SOURCES, test verdi. *METHOD § Reel Studio e date dei set in DATA_SOURCES c'erano già; pytest verde il 17/12.*

## Stili (Oscar, 4/12: "il formato dei reel? i font, gli stili ecc? chi li decide? ... lo stile del reel che abbiamo visto mi piace abbastanza")
- Lo stile è separato dal formato: ogni formato si può montare in ogni stile. Uno stile è un pacchetto di font, colori, sfondi, effetti sul testo e transizioni.
- Gli stili li approva Oscar (sono il marchio); i creator scelgono tra gli stili approvati nello studio, come scelgono il formato.
- Font solo con licenza libera per uso commerciale (Google Fonts, licenza OFL), caricati dal sito; nessun font di terzi copiato.
- Per la beta cinque stili (Oscar, 4/12: "lo stile dei reel che abbiamo tuttora in reel studio va tenuto"; poi "teniamo anche poster e slabwise... bello il retro pixel"):
  - **Studio**: quello di oggi del Reel Studio (scuro, retino, bagliore, slab in vetro; Inter Tight, Unbounded, JetBrains Mono).
  - **Poster**: ispirato al video visto (raggi e retini, scritte spesse con contorno e ombra, prezzo enorme, linea del tempo in alto, colori pieni); nostro, non una copia.
  - **Slabwise**: come il sito (riquadro a fumetto con retino e tinta blu, titolo adesivo giallo con contorno blu inclinato, due nastri di prezzi incrociati, righe con ombra piena, marchio slab/wise; Luckiest Guy, Anton, DM Serif Display, Bricolage Grotesque).
  - **Retro Game Boy**: quattro verdi da console portatile, font a pixel (Press Start 2P), riquadri di testo a doppio bordo con ▼, voto PSA come livello (:L10), barre di valore proporzionali; richiama i giochi dell'epoca senza copiarne grafica, font o personaggi.
  - **Notizia** (Oscar, 4/12: "notizia è super ok, quindi mettiamolo!"): foto della carta sullo sfondo, titolo enorme in Anton maiuscolo, etichetta rossa della sezione, prezzo giallo, striscia rossa in basso con il marchio; per salti, cadute e Allerta prezzo.
- Restano sulla tela come proposte non approvate: Notte, Catalogo d'asta (candidato per le idee con record d'asta).
- Anteprime: tela "Slabwise · Stili dei reel" (https://claude.ai/artifact/Cwyqi9hbSQTYmDArH1GM14).

## Decisioni da Oscar
1. Tempi: sì, motore delle idee, libreria di scene, 4 formati e lo studio che propone entro venerdì 11 (Oscar, 4/12: "ok").
2. Prezzo grande: entrambi, come idee diverse: Slabprice e record d'asta con la data, solo vendite credute o confermate (D355).
3. Valuta: solo euro.
4. Per la beta le stesse idee per tutti i creator.
5. Stili per la beta: Studio, Poster, Slabwise, Retro Game Boy, Notizia (Oscar, 4/12; anteprime riviste di Slabwise e Retro da confermare).

## Verifica (a lavoro chiuso)
