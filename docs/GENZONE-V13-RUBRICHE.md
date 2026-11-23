# GENZONE V13 — Rubriche interattive sul WordPress locale

## Importazione automatizzata delle fotografie approvate — V15

Nel pacchetto è incluso `tools/enrich_localwp_media_v15.py`. È un importer
per **fotografie reali**, non un generatore di immagini. Riceve un manifesto
JSON con: slug esatto dell'articolo, soggetto principale, titolo file Wikimedia
Commons, autore/crediti, licenza verificabile e — facoltativamente — una
seconda fotografia e il link al video/post ufficiale.

Il processo verifica all'origine, durante l'esecuzione, **titolo del file,
licenza dichiarata, risoluzione, collegamento a Commons e corrispondenza
del soggetto**. Solo successivamente carica in WordPress i file autorizzati,
registra i crediti separati e associa la copertina e la fotografia interna
all'articolo. Se un controllo fallisce, blocca l'operazione.

Esempio di schema (dati da sostituire solo con materiale effettivamente verificato):

```json
[
  {
    "post_slug": "slug-esatto-dell-articolo-locale",
    "subject": "Olivia Rodrigo",
    "approved": true,
    "cover": {
      "commons_title": "File:OlivaRO230724 ATL Ballad of a Homeschooled Girl.jpg",
      "license": "CC0 1.0",
      "credit": "Csab6482",
      "license_url": "https://creativecommons.org/publicdomain/zero/1.0/"
    },
    "official_post": {}
  }
]
```

Per testare: `python tools/enrich_localwp_media_v15.py --manifest manifesto.json --mode check`.
Per applicare: servono `WP_USER`, `WP_APP_PASSWORD` (password per le
applicazioni WordPress), il sito LocalWP attivo, il nuovo MU-plugin installato
e l'opzione esplicita `--mode apply --confirm-local`. Le credenziali non
vanno mai inserite nel manifesto né caricate sul repository.

**Attenzione:** l'esempio non crea né pubblica un articolo inesistente.
Per gli articoli storici senza fotografie autorizzate e con soggetto non
identificato, la pipeline non inventa file o licenze. Il manifesto deve
essere preparato con fonti e diritti corretti: questo è il passaggio
editoriale ancora da automatizzare a monte.

---

## Controllo dei 29 articoli e report media — correzione V15

Il controllo precedente mostrava **Da completare** anche per articoli che avevano già
una copertina WordPress o elementi HTML incorporati. Era un falso negativo del
sistema di audit V15: considerava soltanto i nuovi metadati approvati.

La schermata **Strumenti → GENZONE · Controllo media** ora indica, separatamente:
- `Assente`: nessun elemento rilevato;
- `Esistente · diritti da verificare`: copertina WordPress precedente, da controllare;
- `Immagine presente · diritti da verificare`: vecchio tag immagine o blocco immagine;
- `Embed presente · pertinenza da verificare`: iframe o blocco video già nel testo;
- `Link social presente · da verificare`: collegamento diretto a un post/video;
- `Verificata V15` o `Verificato V15`: media con approvazione e metadati V15.

Il pulsante **Esporta report CSV completo** genera un elenco in sola lettura
con ID, slug, titolo, data, stato, ID copertina attuale e tre stati dei media.
Serve a preparare un'operazione in blocco senza aprire ogni articolo.
Il CSV è disponibile soltanto a utenti WordPress autorizzati, con nonce, ed
è protetto da formule malevole inserite nei titoli.

**Importante:** il report distingue la presenza, non prova il diritto di usare
una fotografia, né certifica che un link social riguardi esattamente la notizia.
Gli articoli demo e il test privato possono rimanere nel report tecnico ma
non sono priorità di arricchimento editoriale. Nessun file o articolo viene
eliminato e non viene approvato alcun media automaticamente.

---

## Media editoriali reali — V15 (integrazione in V14)

Il nuovo addon `genzone-media-editor-v15.php` è incluso nello stesso workflow V14. Per ogni articolo esistente compare nella schermata di modifica un riquadro **GENZONE · Fotografie e contenuti social verificati**, con:
- fotografia principale dalla Libreria Media WordPress (scelta guidata, non URL casuale);
- seconda fotografia interna inserita dopo il secondo paragrafo;
- crediti dell'autore, licenza o autorizzazione esplicita, nome del soggetto;
- URL specifico di un video/post ufficiale YouTube, Vimeo, Instagram o TikTok, con indicazione della fonte;
- attivazione soltanto dopo conferma editoriale del rapporto tra soggetto, fonte e diritti.

Il plugin usa `set_post_thumbnail` solo quando la nuova copertina è stata confermata ed è un allegato immagine locale valido; **non elimina le vecchie fotografie** né scarica immagini da altri siti. La foto interna e il video social sono aggiunti alla pagina in fase di rendering, senza alterare il testo salvato. Il video viene incorporato soltanto dopo clic; se il provider nega l'embed, resta il link ufficiale.

**Dove controllare:** WordPress → **Strumenti → GENZONE · Controllo media**. Questo elenco indica, per ogni articolo, se esistono una nuova copertina verificata, foto interna e social/video ufficiale; non sostiene che una vecchia grafica redazionale sia una vera fotografia.

**Limite ancora aperto:** una pipeline può selezionare automaticamente un soggetto plausibile, ma non può dedurre da una foto trovata online il diritto di ripubblicarla. Il codice nuovo crea l'integrazione affidabile, non procura automaticamente immagini con licenza o video ufficiali per tutti gli articoli storici. Per copertura automatica giornaliera serviranno fonti fotografiche con accordi/licenze esplicite e metadati per associare il file all'articolo giusto.

Riferimento funzionale: Webboh usa fotografie attribuite, post/video specifici e data di pubblicazione nel singolo articolo. L'obiettivo è riprenderne i **principi editoriali**, non copiare file, HTML, testi o fotografie non autorizzati.

---

## Pacchetto integrato V14 — installazione e limiti

**Workflow:** `GENZONE V14 POP - rubriche, wallpaper e pubblicita`
(`.github/workflows/build-genzone-rubriche-v13.yml`).
**Artefatto:** `GENZONE-V14-POP-LOCALWP`.
Per installarlo: avvia LocalWP, estrai il nuovo ZIP, esegui
`INSTALLA-GENZONE-RUBRICHE-v13.cmd` incluso (nome storico, contenuto V14);
conferma percorso progetto e WordPress locale. Non riutilizzare vecchi ZIP V13.

- Homepage: il modulo POP viene inserito all'avvio del **loop principale** di WordPress; nei temi che non eseguono un loop sulla homepage potrebbe non comparire. Shortcode alternativo `[gz_pop_home]` da inserire nell'area principale.
- Posta del cuore: il plugin per inviare lettere è ritirato e i menu **classici** verso la vecchia rubrica sono filtrati. Se nel tema Popzine locale esiste una card statica o un menu a blocchi, vanno modificati nel tema locale (non disponibile integralmente nel repository). I contenuti storici non vengono cancellati.
- POP LOVE: usa solo post già pubblicati in `amore-vita` (o `people-gossip` come fallback) con titolo pertinente alle relazioni; indica data e tempo trascorso dalla pubblicazione. Non genera articoli automaticamente.
- Banner: in **Aspetto → Widget**, ove supportato, ci sono quattro aree `GENZONE Pubblicità` (testata, articolo, colonna laterale, mobile). Gli slot top/mobile sono predisposti nella homepage, l'inline negli articoli a partire dal terzo paragrafo se configurato; lo slot sidebar resta disponibile tramite `[gz_ad_slot position="sidebar"]`. Nessun annuncio finto o spazio vuoto. Verificare circuito e regole Altervista prima dell'attivazione.
- Video: eventuali articoli con i metadati `_genzone_verified_video_url` e `_genzone_verified_video_source` possono mostrare embed ufficiali YouTube/Vimeo. Nessun video viene associato automaticamente a notizie senza fonte convalidata.
- Wallpaper: una delle cinque grafiche disponibili viene posta in evidenza ogni giorno. Questo **non** crea ogni giorno cinque file nuovi né introduce automaticamente foto di VIP; queste richiedono licenze idonee e una pipeline separata.

**Verifiche previste dal workflow:** suite Python, sintassi PHP, smoke test PHP V13 e V14, sintassi JS, render PNG e dimensioni. Superare i test non garantisce che il tema locale mostri correttamente i blocchi: controllo visivo indispensabile.

---

## Evoluzione POP — 23 novembre 2026

Il pacchetto V13 ora include anche il modulo **POP Experience**, senza pubblicazione online e senza cancellare vecchi contenuti.

- **POP LOVE**: shortcode `[gz_pop_love]`. Elenca fino a 6 articoli WordPress pubblicati nella categoria esistente `amore-vita` (fallback `people-gossip`); nessuna notizia inventata. Il tema deve mostrare la descrizione dell'archivio perché il modulo venga visualizzato automaticamente lì.
- **POP BATTLE**: shortcode `[gz_pop_battle]`. Tre argomenti di voto a rotazione giornaliera, con voti reali e conteggi conservati separatamente per argomento. Integrato nella rubrica Quiz. La rotazione **non** azzera i voti e non garantisce un nuovo sondaggio inedito ogni giorno.
- **LOVE MATCH**: shortcode `[gz_love_match]`. Gioco locale tra due segni zodiacali, integrato nell'oroscopo, non scientifico, senza raccolta di dati.
- **Pubblicità**: shortcode `[gz_ad_slot position="top"]`, `inline`, `sidebar`, `mobile`. Le zone rimangono invisibili fino a quando un filtro amministrativo `gzpop_ad_markup` fornisce markup autorizzato. Nessun annuncio di prova e nessuno script di terzi incluso.
- **Grafica**: CSS responsive `pop-experience.css`, animazioni hover leggere e rispetto di `prefers-reduced-motion`.
- **Posta del cuore ritirata**: rimosso il modulo pubblico. La vecchia categoria/voce homepage eventualmente definita nel tema WordPress locale va rimossa anche nel tema: questa versione non elimina pagine, categorie o lettere storiche.

Questi componenti sono pronti **nel codice del repository**, non confermano il funzionamento nel LocalWP dell'utente finché non viene creato e installato un nuovo artefatto del workflow, seguito da un test visivo. La raccolta quotidiana di nuovi articoli, la licenza delle foto VIP, gli embed video e la rotazione di nuovi poster restano interventi editoriali separati.

---


**Obiettivo:** rendere finalmente utilizzabili le rubriche già presenti nella homepage di `popzine`, senza creare categorie duplicate o modificare i venti articoli.

## Funzioni realizzate

| Rubrica esistente | Categoria WordPress | Nuova funzione |
|---|---|---|
| Quiz del giorno | `quiz-curiosita/quiz` e `quiz-curiosita` | 3 quiz originali a rotazione giornaliera, 3 domande e risultati immediati |
| Oroscopo | `quiz-curiosita/oroscopo` | 12 segni, selezione amore/amicizia/scuola/lavoro, intestazione settimana reale, contenuto ludico |
| Poster & Wallpaper | `quiz-curiosita/poster-wallpaper` | 3 wallpaper verticali 1080×1920, 1 desktop 1920×1080, 1 poster A4 2480×3508 a 300 DPI |
| Quando è nato? | `people-gossip/compleanni` | calendario cercabile e filtrabile di date documentate, con link alle verifiche |

La nuova versione **riutilizza le categorie, gli slug e le URL esistenti**, senza creare nuove categorie, senza sovrascrivere contenuti e senza rinominare il sito. Per le categorie ancora prive di post, il loro archivio mostra comunque il modulo interattivo anziché soltanto un messaggio di pagina vuota.

## Installazione

1. Avvia LocalWP e il sito `genzone-test.local`.
2. Estrai l'archivio ZIP `GENZONE-V13-RUBRICHE-INTERATTIVE-LOCALWP.zip`.
3. Fai doppio clic su `INSTALLA-GENZONE-RUBRICHE-v13.cmd`.
4. Conferma le due cartelle già proposte: progetto `genzone-automation-main` e WordPress `Local Sites/genzone-test/app/public`.
5. **L'installazione attiva i componenti subito.** Non serve una seconda password, un ulteriore workflow o un secondo comando di importazione.
6. Vai alla homepage GENZONE e usa le card Quiz, Oroscopo e Poster & Wallpaper. La rubrica Compleanni è nella categoria esistente `compleanni`. Premi Ctrl+F5 se il browser ha ancora i vecchi CSS.

Link di esempio (aprirli dal PC che esegue LocalWP):
- http://genzone-test.local/category/quiz-curiosita/quiz/
- http://genzone-test.local/category/quiz-curiosita/oroscopo/
- http://genzone-test.local/category/quiz-curiosita/poster-wallpaper/
- http://genzone-test.local/category/people-gossip/compleanni/

## Aspetti editoriali e privacy

- I quiz sono **giochi originali di intrattenimento**, non test psicologici certificati. Le risposte restano nel browser, non vengono salvate né trasmesse.
- L'oroscopo è presentato come intrattenimento, senza attribuire agli astri capacità scientificamente dimostrate di descrivere le persone. Non inventare eventi astronomici o transiti planetari per simulare precisione.
- La Posta del cuore è stata ritirata: il modulo di invio non è più disponibile. Eventuali lettere già conservate nel database non vengono eliminate automaticamente.
- Il database compleanni contiene **solo alcune date verificate**, con URL consultabili per ogni scheda. Se un giorno non ha schede, non mostra date o persone inventate. Non usa fotografie non autorizzate.
- I wallpaper e il poster sono grafica originale generata dal codice presente nel repository, senza immagini di VIP, screenshot di TikTok o font ridistribuiti. I cinque PNG sono inclusi nell'installer GitHub.
- L'installer non tocca `genzone-local-interactions.php`: **i sondaggi precedenti restano intatti**, con i loro voti.
- L'installer non modifica articoli, categorie, audio, video, fotografie, affiliate link, commenti o gli altri MU-plugin.

## Idee da aggiungere più avanti

1. **Quiz condivisibili:** pagina risultato con collegamento interno a un altro test GENZONE; il punteggio resta sul browser e non richiede login.
3. **Oroscopo compatibilità a due segni:** confronto interattivo per amore/amicizia con testo chiaramente ludico.
4. **Poster del mese:** gallery tematica con versioni smartphone, desktop, tablet e formato A4 stampabile.
5. **Compleanni oggi:** controlli giornalieri su un database editoriale di date con fonti; niente schede finché la data non è verificata.
6. **Collegamenti interni:** dopo il quiz, link a Posta del cuore, agli articoli GENZONE pertinenti e agli altri giochi.

I test GitHub confermano sintassi e presenza delle funzionalità, **non provano la resa visiva dentro il tuo browser LocalWP**. L'esito reale andrà verificato aprendo le categorie dopo l'installazione.
