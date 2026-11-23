# GENZONE — Magazine pop e redazione automatizzata

## PRIORITÀ MEDIA — V15 (inclusa nella build locale V14 aggiornata)

Nuovo add-on WordPress `genzone-media-editor-v15.php`: da **Articoli → Modifica** si possono scegliere fotografie vere dalla Libreria Media, assegnare una copertina, una fotografia interna, autore, licenza e un video/post ufficiale YouTube, Instagram, TikTok o Vimeo. Gli embed vengono attivati solo al clic. Da **Strumenti → GENZONE · Controllo media** è possibile individuare le mancanze dei singoli articoli.

Il processo può essere integrato nell'automazione tramite l'endpoint WordPress autenticato `POST /wp-json/genzone/v1/article-media/{id}` e lo script locale `tools/enrich_localwp_media_v15.py`, che verifica licenze e metadati di fotografie pre-approvate su Wikimedia Commons prima del caricamento. Nessun download da Webboh o da Google Immagini e nessun cambio di copertina privo di permesso.

**Limite attuale:** i vecchi 20 articoli non hanno automaticamente fotografie nuove: servono schede con foto e fonti autorizzate abbinate al soggetto giusto. Il solo aggiornamento del plugin non può procurare questi diritti. Anche la visualizzazione effettiva dipende dal nuovo ZIP installato in LocalWP. Vedi la documentazione V15 in [docs/GENZONE-V13-RUBRICHE.md](docs/GENZONE-V13-RUBRICHE.md).

## NOVITÀ — V14 POP EXPERIENCE (LocalWP)

Il nuovo pacchetto **GENZONE-V14-POP-LOCALWP** viene creato dal workflow
**GENZONE V14 POP - rubriche, wallpaper e pubblicita** (file
`.github/workflows/build-genzone-rubriche-v13.yml`). È sempre un addon
**solo per genzone-test.local**, non pubblica su Internet e non riscrive i post.

- POP LOVE mostra articoli già pubblicati dalla categoria Amore & Vita.
- POP BATTLE mette a rotazione tre domande pop e conserva il conteggio reale dei voti.
- LOVE MATCH appare nell'Oroscopo senza raccogliere dati personali.
- La Posta del cuore è disattivata nel nuovo plugin; eventuali lettere precedenti non vengono cancellate.
- Banner: 4 aree WordPress Widget (testata, articolo, sidebar, mobile), invisibili se vuote.
- Video: possibile embed YouTube/Vimeo solo con URL specifico verificato e fonte presente nei metadati dell'articolo.
- Poster: selezione in evidenza giornaliera di cinque grafiche già disponibili, **non** nuovi poster prodotti automaticamente ogni giorno.
- Homepage: integrazione WordPress nel loop principale; eventuali vecchie card statiche nel tema locale richiedono modifica del tema stesso.

**Installazione:** avvia il workflow V14, scarica il nuovo artefatto,
estrailo e avvia `INSTALLA-GENZONE-RUBRICHE-v13.cmd` incluso nel pacchetto.
Il nome storico del file CMD resta per compatibilità ma il pacchetto deve
essere **V14**. I test GitHub non sostituiscono il controllo visivo su LocalWP.
Non reinstallare un vecchio ZIP V13. Dettagli in
[docs/GENZONE-V13-RUBRICHE.md](docs/GENZONE-V13-RUBRICHE.md).


## RUBRICHE INTERATTIVE: V13 (addon sicuro per LocalWP)

**Plugin ufficiale v13**, senza modificare gli articoli V12:
- Quiz del giorno con risultati originali, senza login.
- Oroscopo nella **categoria già esistente** `oroscopo` (12 segni, 4 temi).
- Posta del cuore: lettere anonime registrate come **private** in WordPress.
- Poster e wallpaper: cinque grafiche PNG originali scaricabili, incluso A4 300 DPI.
- Compleanni: solo date documentate, ricerca per persona e giorno.

**Come installare:** workflow `GENZONE v13 - quiz oroscopo posta compleanni wallpaper` →
scaricare `GENZONE-V13-RUBRICHE-INTERATTIVE-LOCALWP.zip` →
estrarre e avviare **INSTALLA-GENZONE-RUBRICHE-v13.cmd**.

Utilizza le categorie preesistenti di `popzine` (nessuna categoria nuova), non
cancella sondaggi, immagini o articoli. L'esito grafico va controllato
nel browser del proprio LocalWP. Documentazione: [GENZONE V13](docs/GENZONE-V13-RUBRICHE.md).

---

## VERSIONE LOCALE ATTUALE: V12 STABILE (23 novembre 2026)

**Unico percorso di installazione consigliato per LocalWP:** GitHub Actions
**GENZONE V12 stabile - 20 articoli, immagini e social** → scaricare il pacchetto,
estrarlo e aprire **INSTALLA-GENZONE-V12-STABILE.cmd**.

La V12 mantiene i **10 post già pubblicati sul WordPress genzone-test.local**,
prepara e importa **10 articoli nuovi** e verifica lo stato finale di **20 post
pubblicati in locale**, senza inviare nulla a un sito online. Il risultato non
è confermato finché il PC non restituisce **SUCCESS: 20/20**. Il pacchetto
comprende 40 immagini grafiche originali, pertinenti all'argomento e dichiarate
come grafiche, non fotografie reali.

**Per evitare regressioni, non riavviare gli installer v8, v9, v10 o v11
sugli articoli già pubblicati.** Gli script storici rimangono nel repository
per tracciabilità e backup, non sono la procedura consigliata.

- **Instagram + TikTok**: widget sempre visibili sotto gli articoli;
  «Account da collegare» se non esiste ancora un profilo ufficiale.
- **Sondaggi**: mantiene il plugin e i voti già funzionanti.
- **Amazon**: shortcode facoltativo «Compralo su Amazon» disponibile nel
  repository, ma **disattivato** finché i link affiliati non siano approvati.
  Su Altervista va usato il sistema nativo IconA nei limiti delle regole
  applicabili, con la dicitura affiliato Amazon.
- **Fonti e foto reali**: non inventare post social né inserire foto di un
  altro evento/personaggio. Le immagini già utilizzabili sono conservate;
  quelle editoriali originali servono soltanto all'anteprima finché non
  vengono trovate fotografie autentiche con diritti verificati.
- **Backup e ripresa**: non sovrascrivere i post già esistenti; report
  in build/genzone_v12_backups.

[Documentazione completa e procedura V12](docs/GENZONE-V12-STABILE.md).

---

## Documentazione storica delle prime fasi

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

## WordPress LocalWP — articoli multimediali (23/11/2026)

Il collegamento REST locale funziona: l'utente ha confermato l'importazione di **7 bozze** WordPress (ID 157–163), **nessun articolo pubblicato** con il test. Il repository gestisce ora immagini in evidenza e nel corpo con licenze/crediti e ID di Media Library verificati, interviste audio originali con consenso e trascrizione, video autorizzati nella Media Library e riquadri con link a video/podcast ufficiali esterni. Le fonti restano nel dossier; nel testo compaiono solo link contestuali espliciti, senza sezione automatica Fonti.

Per installare gli aggiornamenti sul PC è disponibile l'artefatto del workflow **Pacchetto GENZONE articoli multimedia LocalWP**: estrarre il ZIP e avviare INSTALLA-MULTIMEDIA-ARTICOLI.cmd. Sono eseguiti backup dei file e richiesta la conferma prima di modificare le bozze già importate. Nessuna pubblicazione online. La copertina o un'intervista non compaiono finché non esistono fotografie/registrazioni reali autorizzate e caricate dall'editor nel sito locale.

I passi e i modelli dati sono in [ARTICOLI_MULTIMEDIA.md](docs/ARTICOLI_MULTIMEDIA.md). La successiva fase giochi/oroscopo/pagine sarà affrontata dopo la verifica sul sito locale dei contenuti e dei media.
