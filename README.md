# Gen-Zone — Redazione automatizzata (laboratorio privato)

Repository **privato**, separato da AI Vision. Il sito WordPress locale è genzone-test.local.

## Due moduli operativi, nessuna pubblicazione
1. **Gen-Zone Stories:** controlli della sceneggiatura di sei vignette e dossier per revisione, nessuna generazione di immagini.
2. **Raccolta editoriale:** interroga feed RSS di portali Gen Z, gossip, musica, lifestyle e gaming, rileva duplicati, classifica notizie e prepara segnalazioni con link alla fonte originale, senza riutilizzare il testo degli articoli.

## Stato dei workflow
- **Verifica editoriale Gen-Zone (offline):** testa il codice al push e alle pull request.
- **Prepara bozza Stories (manuale):** crea un dossier offline scaricabile.
- **Raccolta editoriale Gen-Zone (solo dossier):** due volte al giorno o manualmente; crea artefatti privati. Non pubblica nulla.

**Costi API:** zero. Nessuna credenziale richiesta. GitHub Actions è soggetto alle quote del piano.

## Esecuzione sul PC con Python 3.10+
~~~sh
python -m unittest discover -s tests -v
python scripts/check_story.py examples/episode-001.json
python scripts/prepare_draft.py examples/episode-001.json --output build
python scripts/newsroom.py --feeds config/feeds.json --output build/newsroom
~~~
L'ultima istruzione, solo se eseguita, accede ai feed RSS pubblici. I test automatici no.

**Leggi:** docs/REDAZIONE.md e docs/PIANO.md.

## Regole editoriali
- Nessuna copia integrale o rielaborazione automatica non verificata degli articoli di terzi.
- Solo segnalazioni interne; citare le fonti nelle future pubblicazioni.
- Conferma indipendente delle notizie quando serve e attenzione a minori, gossip e reputazione.
- Nessuna fotografia o video senza licenze idonee.
- Nessuna pubblicazione WordPress prima di collaudo e autorizzazione specifica.
- Nessuna chiave API o password nel repository.

## Radar fonti allargato (22/11/2026)
Monitoraggio e catalogo di fonti: Webboh, Cosmopolitan, nss G-Club, Freeda, Vanity Fair, Grazia, Elle, Ginger Generation, Fanpage Gossip, Biccy, Isa e Chia, Multiplayer.it, AnimeClick, Focus, Rockol, Billboard e social rilevanti. I feed RSS vengono testati separatamente: le fonti senza feed rimangono una lista da consultare manualmente o tramite API autorizzate. Social e rumor non sono verifiche di fatti. Vedi [RADAR_FONTI_360.md](docs/RADAR_FONTI_360.md). La classificazione in sottocategorie WordPress richiede la verifica degli ID reali in LocalWP. **Nessuna pubblicazione automatica proveniente dai feed.**
