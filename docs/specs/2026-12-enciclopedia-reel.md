# Enciclopedia per i reel (set, Pokémon, illustratori, carte)
Stato: approvata (Oscar, 4/12: "Va benissimo!"), in costruzione: raccolta fatta, fatti delle schede e tre formati nel motore (D364), curiosità scritte: i primi 21 (set)

## Perché
Oscar, 4/12: "abbiamo bulbapedia come fonte, implementazione subito delle informazioni prese da lì per la scrittura di reel.. ogni set, ogni pokémon deve avere curiosità da scrivere per esso.. ma anche illustratore o altre robe, dobbiamo avere proprio un'enciclopedia di materiale! ... dobbiamo avere TUTTE le informazioni per fare reel di qualità, anche il linguaggio… meno robotico". Oggi le idee del motore (D360) sanno solo prezzi, popolazioni e date: tante varianti dello stesso schema, scritte a stampo.

## Cosa deve fare
1. **Raccolta da Bulbapedia** (API pubblica di MediaWiki, `bulbapedia.bulbagarden.net/w/api.php`, una richiesta al secondo, User-Agent con il nostro nome): la pagina di ogni set del catalogo, inglese e giapponese; di ogni Pokémon del catalogo; di ogni illustratore; di ogni carta del catalogo. Il testo grezzo va nei dati privati (`slabwise-data/data/raw/bulbapedia/`), mai sul sito. Script `scripts/bulbapedia.py`; riprende da dove si è fermato e rilegge una pagina solo se è cambiata.
2. **Fatti in automatico** dalle schede (infobox): per i set, nome giapponese, date di uscita in Giappone e in inglese, numero di carte, mazzi; per le carte, illustratore, nome giapponese, ristampe, numero; per i Pokémon, generazione, tipo, numero del Pokédex; per gli illustratori, nome giapponese e anno di inizio. Sono dati, non testo: vanno direttamente nell'enciclopedia. Risolve anche le date dei set giapponesi che TCGdex non ha.
3. **Curiosità scritte da noi in italiano**: dalle sezioni "Trivia", "Origin" e dalle biografie, una o più schede brevi per soggetto, con parole nostre e il link alla pagina di partenza. Le scrivo io a blocchi, nell'ordine del Market Cap: prima tutti i set del catalogo, poi i 150 Pokémon più importanti, i 100 illustratori con più carte, le 500 carte più care; poi il resto. Nessun testo copiato.
4. **Enciclopedia** nel repository del motore, `data/enciclopedia/` (set, pokemon, illustratori, carte): per ogni soggetto i fatti, le curiosità, la fonte e la data. Un controllo automatico verifica che ogni curiosità abbia la fonte e che nessuna riproduca il testo di partenza (frasi di 8 parole uguali).
5. **Il motore delle idee la usa**: formati nuovi "Lo sapevi?" (un set, un Pokémon, un illustratore, una carta), "L'illustratore" (le sue carte più care), "In Giappone prima" (quanto prima è uscito il set in Giappone); le idee che ci sono già prendono una curiosità come scena e nel copione.
6. **Linguaggio**: ganci, scene e copioni riscritti da capo, più parlati, con più varianti per formato che ruotano, in modo che due idee dello stesso formato non suonino uguali.
7. **Più idee davvero diverse**: lo studio oggi mostra 10 idee per ricerca e al massimo 2 per formato; con l'enciclopedia ogni ricerca (un Pokémon, un set, un illustratore) ha anche le sue curiosità, e la lista si allunga con "mostra altre".

## Cosa non fa
- Non pubblica testo di Bulbapedia (la sua licenza, CC BY-NC-SA 2.5, non permette l'uso commerciale): sul sito e nei reel solo fatti e parole nostre.
- Non usa intelligenza artificiale a pagamento (P19).
- Non tocca prezzi, motore, indici.

## Finito quando
- [ ] Raccolte le pagine di tutti i set, i Pokémon, gli illustratori e le carte del catalogo (o la lista di quelle che Bulbapedia non ha).
- [ ] Ogni set del catalogo ha i fatti della scheda e almeno una curiosità; i primi 150 Pokémon e i primi 100 illustratori almeno due.
- [ ] Il controllo su fonte e testo copiato passa su tutta l'enciclopedia.
- [ ] Il motore scrive idee "Lo sapevi?" per set, Pokémon, illustratori e carte; le idee di prima hanno una curiosità quando c'è.
- [ ] Ganci e copioni riscritti; nello studio, per "Charizard", "Base Set" e "Mitsuhiro Arita" almeno 10 idee diverse.
- [ ] DATA_SOURCES (Bulbapedia), METHOD 8d, test verdi.

## Decisioni da Oscar
1. Un repository a parte per lo studio: per ora no (raccolta nei dati privati, enciclopedia nel motore); se lo studio cresce lo spostiamo. **Ok** (Oscar, 4/12).
2. Fonte nei reel: nessuna menzione di Bulbapedia nei video (sono parole nostre); nella pagina dell'enciclopedia per noi il link c'è sempre. **Ok** (Oscar, 4/12).

## Verifica (a lavoro chiuso)
