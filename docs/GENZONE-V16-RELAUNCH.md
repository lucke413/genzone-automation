# GENZONE V16 — ripartenza editoriale (solo LocalWP)

## Obiettivo e linea editoriale

Rifondare il magazine **GENZONE**, prendendo spunto dalla logica editoriale dei siti pop come Webboh **senza copiarne articoli, fotografie, CSS o HTML**. Prima le notizie sui protagonisti reali: gossip verificato, Amici, reality, trasmissioni, creator, coppie e flirt, musica. Titoli riconoscibili, curiosità motivate, 200+ parole utili, dati e date veri, aggiornamento quotidiano e archivio conservato dopo il rilancio.

Lo stile originale del sito resta nero, viola, fucsia, lime e bianco. Le rubriche POP LOVE, POP BATTLE, oroscopo, Love Match, quiz e sondaggi restano attive.

**NON è una pubblicazione automatica di notizie copiate da Webboh**: occorrono contenuti originali con verifiche, fotografie autorizzate, crediti, video o Reel del post esatto e approvazione editoriale.

## Procedura per azzerare i vecchi contenuti

Questo reset è **irreversibile senza backup** ed è eseguito **solo sul computer** dall'utente in ambiente LocalWP, mai da GitHub Actions.

1. Avvia LocalWP e apri il sito `genzone-test`. In LocalWP seleziona **Open Site Shell**. Il comando `wp` deve essere disponibile nella shell.
2. Estrai **GENZONE-V16-RELAUNCH-LOCALWP.zip** in una cartella locale, senza copiare il suo contenuto sopra il database.
3. Da **Open Site Shell** esegui **RESET-GENZONE-V16.cmd** dalla cartella estratta (puoi trascinare il percorso nella shell). Se hai estratto il pacchetto in `C:\GENZONE-V16`, puoi eseguire `"C:\GENZONE-V16\RESET-GENZONE-V16.cmd"`.
4. Verranno mostrati i conteggi degli articoli e delle immagini/allegati. Il reset non avviene finché non digiti la frase esatta **CANCELLA TUTTO GENZONE**.
5. Prima dell'eliminazione, lo script crea **database-completo.sql**, **uploads-originali.zip**, manifest JSON e checksum SHA256 dentro una nuova cartella `genzone-backup-PRIMA-RESET-...` in **Documenti** di Windows, esterna all'installazione LocalWP.
6. Se il backup SQL o ZIP fallisce, **nessuna cancellazione viene eseguita**. A backup verificato, lo script elimina tutti i post `post_type=post` e gli allegati `post_type=attachment`, verifica che ne rimangano zero e conserva il percorso di ripristino.

**Attenzione:** anche loghi e favicon presenti nella Libreria Media saranno eliminati, perché è stato richiesto lo svuotamento totale della galleria. Prima del reset salvali a parte, se vuoi riutilizzarli. I file non gestiti da Media Library potrebbero rimanere nella cartella uploads; lo script NON elimina indiscriminatamente file usati da tema/plugin.

La pulizia **non** cancella pagine WordPress, tema Popzine, plugin, database delle opzioni, categorie, menu, sondaggi o voti. Tutti i permalink dei vecchi articoli rimossi daranno 404, finché non li recuperi/ridirigi. Questo è un reset locale di sviluppo, non di un sito già online indicizzato.

### Ripristino

Se serve ripristinare, utilizzare LocalWP **Open Site Shell** e WP-CLI `wp db import <percorso-database-completo.sql>`, poi estrarre `uploads-originali.zip` dentro `wp-content` (lo ZIP contiene già la cartella `uploads/`) ripristinando la struttura originale. Eseguire sempre prima una copia della nuova situazione in caso di ripristino. Lo ZIP conserva la cartella `uploads` come radice.

## Installazione componenti magazine

Dopo il reset, esegui `INSTALLA-GENZONE-V16.cmd` dalla cartella del pacchetto. L'installer copia i moduli WordPress già in uso e il nuovo shortcode Amazon; esegue un backup dei file modificati, **non** cancella articoli autonomamente.

Il plugin V16 include lo shortcode editoriale:

`[gz_amazon_pick asin="B012345678" title="Prodotto pertinente" context="Perché è citato nell’articolo" approved="yes"]`

Il codice ASIN è soltanto un esempio di formato, non una raccomandazione. Il prodotto deve essere reale e pertinente; il tag di affiliazione può essere configurato tramite l'opzione WordPress `gz16_amazon_affiliate_tag` da un amministratore. Gli eventuali link includono dichiarazione di affiliazione e `rel="sponsored nofollow"`. Non vengono inventati prezzi o sconti, né copiate immagini Amazon.

### Tutte le integrazioni disponibili

- **Copertine fotografiche:** soltanto fotografie autorizzate in WordPress Media Library, con fonte e soggetto esatto; per importazioni Commons, `tools/enrich_localwp_media_v15.py`.
- **Foto interne:** immagini distinte, con crediti e licenze separati, inserite dopo i paragrafi.
- **Video e Reel:** link esatti e verificati di YouTube, Vimeo, Instagram e TikTok; player attivato solo al clic e fallback ufficiale se l'embed non funziona.
- **Audio:** Spotify, SoundCloud, interviste e clip audio **solo** quando esistono media originali autorizzati e chiaramente attribuiti; nessuna registrazione simulata.
- **Amazon:** prodotti realmente pertinenti, nessuna foto/prezzo non autorizzati, disclosure affiliati.
- **Leggi anche:** collegamenti interni verso soli articoli già pubblicati.
- **Quiz, sondaggi e poster:** rubriche mantenute; i vecchi poster generici sono asset temporanei e NON costituiscono il catalogo fotografico a rotazione ancora da costruire.

## Pubblicazione — nuovo motore V16

L'archivio `content/v16-drafts` nella cartella estratta inizia **vuoto**. I nuovi articoli NON sono inventati in assenza di fonti. Prima di pubblicare prepara schede JSON della notizia con:
- `headline`, `body`, `sources` (almeno una fonte primaria per le news);
- `photo.status=cleared`, `photo.wp_media_id`, soggetto, credit, licenza e pagina sorgente;
- `media[]` per eventuali video, Reel, immagini interne, audio con permessi e URL del post esatto;
- `review` con fatti, originalità, diritti e approvazione verificati;
- `amazon[]` solo per prodotti pertinenti, verificati e con disclosure.

Verifica qualità da **cartella del pacchetto**:

`python scripts/v16_editorial_gate.py --directory content/v16-drafts`

Il motore `python scripts/localwp_publish_v16.py --mode check` non pubblica.
La pubblicazione effettiva avviene soltanto con LocalWP accessibile, credenziali WordPress tramite variabili `WP_URL`, `WP_USER`, `WP_APP_PASSWORD`, e comando:

`python scripts/localwp_publish_v16.py --mode publish --confirm-live`

**Importante:** non vengono pubblicate automaticamente notizie nuove senza un catalogo editoriale verificato e fotografie autorizzate. Le chiavi e password non vanno committate su GitHub. Limite di massimo 6 articoli pubblicati al giorno; deduplicazione e controlli permangono.

## Stato di consegna

Il workflow GitHub genera il pacchetto **GENZONE-V16-RELAUNCH-LOCALWP** con reset, moduli, installer e controlli. Non può raggiungere `genzone-test.local` e non cancella dati del tuo computer. La pulizia e la nuova pubblicazione sono operazioni sul LocalWP locale; senza esecuzione del reset sul PC, nessun vecchio post o media viene eliminato.

## Workflow editoriali attivi dopo il reset

- `GENZONE V16 - scouting gossip creator e reality`: raccolta metadati di news, deduplica e shortlist due volte al giorno (UTC 07:37 e 15:37). Crea solo dossier, **non pubblica** senza verifica editoriale.
- `GENZONE V16 - reset e rilancio editoriale multimediale`: controlla e confeziona il pacchetto con plugin, installer, reset e validazione.
- I vecchi workflow di preparazione edizione e raccolta RSS sono stati lasciati manuali, senza schedule ricorrente. I vecchi workflow di build V9/V12 non pubblicano sul PC: si limitano a costruire pacchetti e non devono essere riutilizzati per il rilancio V16.

I primi articoli V16 devono essere redatti e approvati dopo il reset. Il pacchetto non include notizie preconfezionate, foto di VIP non autorizzate o un publisher automatico privo di revisione.
