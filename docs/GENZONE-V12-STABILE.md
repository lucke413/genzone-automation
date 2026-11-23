# GENZONE V12 — magazine stabile, 20 articoli sul solo LocalWP

## Obiettivo
Dieci articoli esistenti restano intatti come post (stessi ID, titoli, categorie e contenuti). Altri dieci articoli nuovi e verificabili vengono pubblicati SOLO sul WordPress `genzone-test.local`. Nessuna pubblicazione esterna.

Il pacchetto comprende 10 dossier editoriali nuovi, 40 PNG redazionali originali (20 copertine e 20 immagini interne), un MU-plugin social/affiliazione e uno script di importazione idempotente. Le copertine già assegnate vengono preservate; solo gli articoli senza foto ricevono una grafica originale esplicitamente riconoscibile come tale. Le infografiche interne si aggiungono SENZA riscrivere il testo o cancellare altri media.

## Installazione sul PC Windows
1. Avvia LocalWP e il sito GENZONE.
2. Scarica ed estrai lo ZIP, senza separare le sottocartelle.
3. Avvia `INSTALLA-GENZONE-V12-STABILE.cmd`.
4. Conferma la cartella del progetto (genzone-automation-main) e la vera cartella WordPress (Local Sites/genzone-test/app/public).
5. Accetta l'avvio del comando `ATTIVA-GENZONE-V12-20-ARTICOLI.cmd` e inserisci le credenziali PER LE APPLICAZIONI WordPress.
6. Scrivi `PUBBLICA 20 SOLO LOCALWP` quando viene chiesto.
7. Cerca il risultato `SUCCESS: 20/20 GENZONE articles published with cover and inline visual on LocalWP only.` e il report `build/genzone_v12_backups/GENZONE-V12-VERIFICA-20-ARTICOLI.json`.

Se si verifica un timeout, non reinstallare V8/V9/V10/V11: riavvia lo stesso comando V12. I media e i post esistenti vengono cercati prima della creazione, evitando duplicazioni in caso di ripresa. Un salvataggio incerto non viene ripetuto alla cieca.

## Dieci articoli nuovi
- Instagram Teen Accounts, novembre 2026 — Trend & Viral / Social e Creator
- Spotify Home, nuovi controlli — Musica / Streaming Musicale
- Netflix, cosa guardare a novembre — Cinema & TV / Serie TV e Streaming
- The Remarried Empress su Disney+ — Cinema & TV / Serie TV e Streaming
- Xbox Game Pass, seconda ondata di novembre — Game & Tech / Videogiochi
- YouTube Creator Premieres — Trend & Viral / Social e Creator
- FoodTok, ricette e creator — Lifestyle / Food e Trend
- Pinterest, hobby creativi — Lifestyle / Hobby e Creativita
- Spotify Wrapped: prepararsi — Musica / Streaming Musicale
- Amicizia e chiarimenti dopo una discussione — Amore & Vita / Amicizia

Le fonti primarie sono nei JSON. Non inventare news, pubblicazioni, date, follower, audio o dichiarazioni.

## Fotografie, copertine e media
La priorità resta trovare fotografie autentiche *del soggetto esatto* dell'articolo e verificare i diritti. Le grafiche V12 NON sono fotografie, screenshot social o immagini promozionali ufficiali: hanno indicazione visiva "GRAFICA REDAZIONALE ORIGINALE". Servono a evitare vuoti di layout nel test mentre si individua materiale con licenza. Per The Body non utilizzare scene TV estranee. Nessuna immagine viene cancellata automaticamente e nessuna didascalia superflua viene aggiunta.

Il MU-plugin rende sempre visibili Instagram e TikTok sotto gli articoli; se i profili GENZONE non sono stati collegati mostra "Account da collegare" senza link falsi. Un post esterno va verificato per URL e contenuto specifici, mai rimpiazzato da una foto casuale. L'anteprima Instagram contestata viene sospesa solo nella visualizzazione locale finché non viene convalidata.

I sondaggi precedenti restano installati e i voti conservati.

## Amazon — preparato ma disattivato
La nuova funzione offre una card "Compralo su Amazon" SOLO per articoli realmente relativi a un prodotto. Non genera tag affiliati, prezzi, sconti o ASIN inventati. Lo shortcode facoltativo è `[genzone_amazon title="Prodotto pertinente" url="https://www.amazon.it/dp/ASIN?tag=ID_VERIFICATO" note="Perché è utile"]` e di default non mostra nulla.

Per una pubblicazione su Altervista NON basta attivare il shortcode: Altervista indica il servizio IconA come affiliazione consentita per i suoi blog. Occorre usare la funzionalità nativa IconA e i suoi link effettivamente consentiti. Nel sito e vicino ai link pubblicitari predisporre l'informativa obbligatoria Amazon:

> In qualità di Affiliato Amazon io ricevo un guadagno dagli acquisti idonei.

Riferimenti ufficiali:
- https://programma-affiliazione.amazon.it/help/node/topic/GPXFHVYZMTGPUMPE
- https://programma-affiliazione.amazon.it/help/operating/agreement/
- https://tutorial.altervista.org/link-di-affiliazione-icona/

Non abilitare la funzione su un sito pubblico senza verifica dei link e delle condizioni.

## Sicurezza e qualità
- L'importer rifiuta domini diversi da genzone-test.local e controlla anche le impostazioni REST WordPress.
- Prima delle modifiche crea backup dei post esistenti.
- I dieci post originali non vengono ricostruiti dal JSON e non perdono fotografie, audio, video o link.
- L'esito "20/20" compare solo se la nuova lettura dei venti articoli conferma stato pubblicato, copertina assegnata, immagine interna e categoria.
- Il test GitHub conferma la costruzione e i test unitari, non sostituisce il controllo visivo sul PC.
- Prima di pubblicare online: rivedere notizie, fonti, diritti, fotografie e comportamento del tema.
