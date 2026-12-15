# I 32 voti lontani dalle loro vendite
Stato: in corso (15/12); prova §84 non passata (D392)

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

## Verifica (a lavoro chiuso)
