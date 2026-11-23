# GENZONE — diagnosi reale e protezione regressioni (23 novembre 2026)

**Contesto**: report di sola lettura `GENZONE-DIAGNOSI-LEGGIMI.zip` proveniente dal LocalWP `genzone-test.local`, acquisito il 23/11/2026 alle 12:54.

## Risultati confermati

- Tema reale: `popzine`, Gen-Zone Concept B; la homepage è generata da `wp-content/themes/popzine/front-page.php`.
- Homepage hero: `$hero_query = pz_posts(4,...)` e rendering foto `pz_post_image()`.
- Gli articoli GENZONE recenti ID **214** TikTok Family Pairing, **213** Game Awards, **212** beauty Pinterest avevano `featured_media=0`. La homepage mostrava i segnaposto viola proprio perché questi tre post erano i più nuovi.
- Gli altri sette articoli comprendevano **sei copertine valide** (ID 157–161 e 163); ID 162 Netflix *The Body* rimane senza copertina per evitare una falsa foto. Due fotografie interne erano presenti nei post ID 160 e 161.
- Le immagini originali (ID media 184–192) sono presenti in Libreria Media e su disco. Non vanno cancellate né ricaricate indiscriminatamente.
- I dieci post pubblicati non contenevano elementi HTML `<audio>`, `<video>` o `<iframe>`; audio e video DEMO sono file separati, non prove di registrazioni/interviste da usare negli articoli reali.
- La homepage contiene anche un blocco Gutenberg `core/latest-posts` con intestazione «Articoli recenti»; la v10 non lo aggiornava direttamente.
- I sondaggi v9 funzionano: non alterare il loro MU-plugin o i voti.

## Correzione locale v11

Per questa diagnosi è stato predisposto un pacchetto locale, **`GENZONE-V11-CORREZIONE-REALE-HOMEPAGE.zip`**, fornito nella conversazione. L'installer copia `repair_genzone_v11.py` nel progetto e `genzone-v11-articoli-recenti.php` tra i MU-plugin di **LocalWP**. Controlla la corrispondenza esatta di `front-page.php` prima di apportare una piccola modifica con backup.

- La hero e «In evidenza» danno priorità agli articoli **con foto in evidenza reale** e non propongono vecchie demo.
- Vengono cercati tre materiali **attinenti e riutilizzabili** da Wikimedia Commons per TikTok, Game Awards e beauty; verifica della licenza prima del download e assegnazione ai soli tre articoli previsti.
- Il blocco `core/latest-posts` viene reso con vere miniature, categorie e data.
- Il plugin card v10, potenzialmente conflittuale, viene disattivato e salvato; **sondaggi, widget social e contenuto degli articoli rimangono invariati**.
- Backup locali in `build/genzone_v11_backups/`.
- Nessuna modifica al sito online.

## Regola permanente per gli aggiornamenti successivi

**Mai ricostruire l'intero HTML di un post WordPress già pubblicato se questo può perdere fotografie, video, audio, link e aggiunte redazionali.** Il sistema deve fare un confronto prima della scrittura: foto in evidenza, elementi `img`/`video`/`audio`/`iframe` e contenuti social non si eliminano in silenzio. Bloccare e chiedere revisione in caso di differenze incerte.

Le fotografie devono essere pertinenti al soggetto **esatto** della notizia. Cercare attivamente immagini ufficiali e verificarne i diritti. Per *The Body*, mai una foto di una partita in TV o simile. I crediti sotto le immagini sono riservati a necessità di licenza o editoriali.

**Non rieseguire v8/v9/v10 per correggere questo problema**, altrimenti si rischia una nuova regressione. Il pacchetto v11 non afferma di aver riparato il PC: il log locale dopo installazione è necessario per confermarlo.
