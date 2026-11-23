# GENZONE V9 — guida pratica per il magazine locale

**Ambiente:** SOLO LocalWP genzone-test.local. Il codice rifiuta URL pubblici. Il repository GitHub non può raggiungere automaticamente il PC dell'utente: installazione con ZIP e conferma esplicita.

## Cosa cambia rispetto alla v8

- 7 articoli esistenti aggiornati, preservando gli stessi ID/slug, e 3 nuovi pezzi originali verificabili:
  - TikTok Family Pairing (20 novembre 2026) — Trend & Viral / Social e Creator
  - The Game Awards 2026 (nomination di novembre, premiazione del 10 dicembre) — Game & Tech / Videogiochi
  - Tendenze beauty autunno-inverno 2026 (report Pinterest) — Beauty / Make-up e Tendenze
- Categorie WordPress **gerarchiche**, mantenendo il parent dell'articolo.
- Pagine locali /genzone-categorie/, /genzone-social/ e /genzone-sondaggi/.
- Widget «Instagram» e «TikTok» **non collegati** (nessun account o numero follower inventato). I post social citati nelle notizie hanno link al contenuto originale.
- Sondaggi con CSS fucsia/lime, quattro scelte, contatori REALI nel WordPress locale, senza raccogliere nomi o IP. Un cookie di 90 giorni per limitare a un voto per browser; non è un sistema antifrode, e i risultati restano di test.
- Copertina di The Body rimossa: il tema deve mostrare il titolo senza una fotografia estranea. Il link va alla scheda/trailer ufficiale Netflix. Non scaricare locandine o fotogrammi senza diritti.
- Instagram Samurai Jay–Isobel: soltanto il post originale di Isobel citato da Radio 105, con permalink diretto https://www.instagram.com/p/Df2VpF-CraN/. Può richiedere login a Instagram. Il secondo post generico è stato escluso.
- Didascalie visibili soltanto su richiesta esplicita o quando servono le attribuzioni previste dalla licenza; testo alternativo e crediti restano nei metadati.

## Come installare e verificare

1. Avvia LocalWP e il sito genzone-test.local.
2. Estrai il pacchetto GENZONE-V9-CATEGORIE-SOCIAL-SONDAGGI.zip.
3. Doppio clic su **INSTALLA-GENZONE-V9.cmd**.
4. Conferma la cartella del progetto e quella della **vera installazione WordPress di LocalWP**. Il sistema copia in wp-content/mu-plugins/genzone-local-interactions.php il modulo locale per sondaggi/social; crea un backup se esiste già.
5. Quando richiesto, avvia **ATTIVA-GENZONE-V9-LOCALWP.cmd** e inserisci SOLO le credenziali applicative WordPress. Per autorizzare l'aggiornamento dovrai scrivere **ATTIVA SOLO LOCALWP**. Nessuna pubblicazione online.
6. Apri:
   - http://genzone-test.local/ — homepage con i dieci articoli
   - http://genzone-test.local/genzone-categorie/ — sottocategorie cliccabili e assegnazioni
   - http://genzone-test.local/genzone-social/ — widget Instagram/TikTok non collegati
   - http://genzone-test.local/genzone-sondaggi/ — sondaggi di test con votazione
   - WordPress → Media → Libreria, filtro audio, per verificare i file caricati dal precedente test multimediale.
7. Controlla il post The Body: NESSUNA immagine generica di televisore; solo il link al trailer Netflix. Controlla il post di Samurai Jay: link al post originale di Isobel.
8. Controlla in WordPress → Articoli → Tutti gli articoli, poi modifica una notizia e verifica le due categorie assegnate: principale + sottocategoria.

## Limiti consapevoli

- Nessuna nuova immagine viene scaricata o inventata dalla v9: sono riutilizzate soltanto le foto Commons autentiche che la v8 ha già caricato. Se manca una foto idonea, l'articolo resta senza copertina.
- I nuovi pezzi NON sono stati marcati «approvati» nei documenti sorgente GitHub. La pubblicazione sul PC serve solo per verificare la navigazione, non per il lancio pubblico.
- Un test effettuato su un repository remoto NON verifica le particolarità del tema WordPress locale, i cookie del browser o il comportamento degli iframe su smartphone: serve aprire le pagine in LocalWP.
- Sondaggi aggregati nel WordPress locale: protezione semplice per browser, non servizio di voto certificato; un visitatore può aggirare il cookie. Non mostrare questi conteggi come risultati di un sondaggio pubblico finché non avremo verificato antispam, privacy e moderazione.
- Il MU-plugin è attivo sul singolo sito LocalWP. Rimuoverlo dalla cartella wp-content/mu-plugins/ per disattivare widget e sondaggi. I conteggi restano nelle opzioni del database locale finché non eliminati.
- Su una installazione WordPress con tema diverso, sidebar e menu non vengono alterati automaticamente: social, categorie e sondaggi si vedono nelle pagine dirette e in fondo agli articoli.

## Google login — da preparare, non attivare in questa fase

Per il futuro login Google conviene:
1. Tenere **lettura di articoli e voto anonimo** accessibili anche senza account.
2. Attivare il login soltanto dopo dominio HTTPS pubblico, privacy policy, gestione consenso e diritti utenti (accesso, cancellazione/export dei dati).
3. Configurare Google OAuth con client ID e secret sul sito finale, redirect URI ammessi e protezione CSRF/state. Non copiare credenziali in GitHub né nello ZIP.
4. Definire se il login serve a salvare preferiti, commentare, votare in modo robusto o ricevere newsletter. Per un magazine rivolto anche a minorenni sono necessari ulteriori controlli.
5. Testare il tutto su staging con utenti volontari prima di abilitarlo online.

## Cosa prendere da Webboh senza copiarne l'identità

- Gerarchia editoriale visibile, notizie contestualizzate, date esplicite e nessuna falsa novità.
- Sondaggi brevi legati alle rubriche, più pagina dedicata a quiz e giochi.
- Link a media originali di creator quando pertinenti, con chiara distinzione tra notizia, rumour e dichiarazione ufficiale.
- Riassunti audio futuri, distinguendo l'audio sintetico dall'intervista vera.
- Accesso facoltativo con Google solo se serve davvero una funzione personale.
- Design GENZONE indipendente: nero, viola, fucsia, lime e bianco.
