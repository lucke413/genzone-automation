# GENZONE — articoli multimediali: guida operativa

**Stato:** codice implementato e testato offline. Gli asset effettivi devono ancora essere autorizzati e caricati nella Media Library del WordPress locale. Nessun download automatico da siti terzi.

## Fonti
Manteniamo tutte le fonti nel campo sources del JSON editoriale. Il programma non aggiunge più una sezione Fonti a fondo articolo. Per una citazione contestuale, nel testo usare la sintassi come questa:

Secondo [[source:0|la nota ufficiale della Rai]], ...

0 è la prima voce dell'array sources, 1 è la seconda. Il link HTTPS viene costruito solo dalla voce dichiarata in sources e viene escapato. Le bozze originali di gossip, Sanremo, Netflix e TikTok hanno già collegamenti contestuali nel repository.

## Foto di copertina
Verificare licenza e identità dell'autore, condizioni per l'uso editoriale/commerciale ed eventuali diritti d'immagine. Caricare manualmente il file legittimo in WordPress → Media → Aggiungi nuovo e ricavare il suo ID reale.

Sostituire il campo photo del JSON con dati REALI secondo questo modello, dove 123 è solo un esempio:
~~~json
{
  "status": "cleared",
  "wp_media_id": 123,
  "source_page": "https://esempio.org/pagina-originale",
  "licence": "licenza verificata",
  "credit": "autore effettivo",
  "alt": "breve descrizione fedele"
}
~~~
Se la foto non è autorizzata, mantenere status none/review_needed, non usare cleared. L'importatore associa come featured_media l'ID locale solo se tipo immagine e metadati sono corretti. La posizione grafica della copertina dipende dal tema; il testo di attribuzione viene inserito nell'articolo.

## Foto dentro il pezzo
Aggiungere oggetti di questo tipo all'array media:
~~~json
{
  "type": "inline_image",
  "status": "cleared",
  "wp_media_id": 124,
  "source_page": "https://esempio.org/pagina-foto",
  "licence": "licenza verificata",
  "credit": "fotografa",
  "alt": "Cantante sul palco",
  "caption": "Durante il concerto",
  "placement": "after_paragraph_2"
}
~~~
Placement può valere after_paragraph_1, after_paragraph_2, ... after_paragraph_99 o end. Il primo paragrafo è l'occhiello iniziale del testo. Il sistema verifica il numero dei paragrafi, mostra didascalia e attribuzione.

## Interviste audio originali
Solo registrazioni di interviste reali, con consenso documentato e diritto di diffusione. La registrazione dev'essere caricata manualmente nella Media Library. Per minori occorrono ulteriori verifiche e consensi. La trascrizione dev'essere accurata e priva di informazioni riservate.
~~~json
{
  "type": "audio_interview",
  "status": "cleared",
  "wp_media_id": 125,
  "title": "La musica raccontata da un'artista",
  "interviewer": "Redazione GENZONE",
  "interviewee": "Nome reale dell'intervistato",
  "consent_recorded": true,
  "transcript": "Intervistatore: ...\nArtista: ...",
  "source_page": "https://esempio.org/diritti",
  "licence": "autorizzazione editoriale verificata",
  "credit": "GENZONE"
}
~~~
Il programma produce un audio player con pulsanti di controllo e preload none, con trascrizione espandibile. Non genera audio e non attribuisce frasi o voci sintetiche a persone reali.

## Video propri/autorizzati
Caricare legalmente il file video nella Media Library e usare:
~~~json
{
  "type": "video_file",
  "status": "cleared",
  "wp_media_id": 126,
  "title": "Intervista video originale",
  "source_page": "https://esempio.org/diritti",
  "licence": "diritti di riproduzione verificati",
  "credit": "GENZONE"
}
~~~
WordPress mostrerà il player HTML5 senza autoplay. Il supporto al formato dipende da hosting e browser.

## Video e podcast di altri creator
Usare solo riferimenti ufficiali verificati a YouTube, Vimeo, TikTok, Instagram, Spotify o SoundCloud. Esempio SINTATTICO, da sostituire con una URL reale e pertinente:
~~~json
{
  "type": "official_video",
  "status": "reviewed",
  "title": "Video sul canale ufficiale",
  "provider": "youtube",
  "url": "https://www.youtube.com/watch?v=dQw4w9WgXcQ",
  "official_account_confirmed": true
}
~~~
Per un podcast su Spotify o SoundCloud cambiare il tipo in official_audio. Il link dev'essere a uno specifico video/episodio, non alla homepage o a un canale generico.

Per tutelare privacy e diritti, il codice produce una scheda con click per aprire il contenuto sulla piattaforma. Non incorpora iframe di terze parti e non attiva autoplay. L'integrazione di player esterni click-to-load dentro il sito rimane attività separata, da realizzare lato tema/plugin previo collaudo privacy.

## Sicurezza e pubblicazione
- Media candidate/review_needed/rejected non vengono inclusi in pagina e quelli in attesa di revisione impediscono la pubblicazione.
- File locali vengono letti esclusivamente dalla Media Library del sito LocalWP e la URL deve restare all'interno degli upload di quel sito.
- Pubblicazione automatica ancora disattivata. Il sito online e la cartella giochi/oroscopo non vengono modificati.
- Il refresh aggiorna solo bozze GENZONE con titolo e slug attesi, facendo backup dei contenuti prima di modificarli; non aggiorna articoli pubblicati.
- Senza media reali e autorizzati, non appariranno foto, registrazioni audio o video: il sistema è pronto a usarli, ma non li inventa.

## Sequenza di lavoro
1. Raccogliere fotografie/video originali o licenziati, con link, autore e licenza.
2. Realizzare interviste audio reali con liberatoria e trascrizione verificata.
3. Caricare media autorizzati nel WordPress di test e inserire gli ID nel dossier.
4. Aggiornare solo le bozze e verificare in anteprima PC e telefono.
5. Revisionare contenuti e diritti prima di ogni pubblicazione. Solo dopo, lavorare su giochi, oroscopo e le altre pagine.

## Articoli ricchi: foto multiple, video e Reel tra i paragrafi (v6)

Un articolo GENZONE può avere **una foto di copertina** nella proprietà photo e un numero variabile di fotografie ulteriori nella lista media. L'ordine della lista e il campo placement determinano l'impaginazione. Ogni elemento della lista media, non solo le foto, supporta after_paragraph_1, after_paragraph_2, ... after_paragraph_99 oppure end.

Esempio di un video originale nel corpo (ID e permessi soltanto dimostrativi):

~~~json
{
  "type": "video_file",
  "status": "cleared",
  "wp_media_id": 126,
  "title": "Dietro le quinte",
  "source_page": "https://esempio.org/diritti",
  "licence": "licenza verificata",
  "credit": "GENZONE",
  "placement": "after_paragraph_4",
  "presentation": "landscape"
}
~~~

Un Reel verticale originale è un video_file con presentation uguale a "reel", che presenta il filmato in un lettore 9:16, sempre con controlli manuali. Per un Reel reale già pubblicato su Instagram/TikTok si può usare invece una scheda "official_video" (account e URL verificati) al punto desiderato:

~~~json
{
  "type": "official_video",
  "status": "reviewed",
  "title": "Reel sul profilo ufficiale",
  "provider": "instagram",
  "url": "https://www.instagram.com/reel/ID_REALMENTE_VERIFICATO/",
  "official_account_confirmed": true,
  "placement": "after_paragraph_3",
  "display": "embed",
  "presentation": "reel"
}
~~~

display="embed" realizza una cornice che prova a caricare il player ufficiale **soltanto dopo il clic del lettore**; display="link" lascia soltanto la scheda verso la piattaforma. La disponibilità del player dipende dalle regole della piattaforma, dal browser e da eventuali filtri del tema WordPress. Rimane sempre un collegamento esterno utilizzabile. Non è un sistema di download o duplicazione dei Reel e non crea richieste al sito esterno prima del clic.

## Altri articoli in fondo: "Leggi anche" e "Da non perdere"

Nel JSON di ciascun articolo è ora disponibile recommendations:

~~~json
{
  "recommendations": {
    "max_related": 3,
    "auto_same_category": true,
    "related_slugs": [],
    "highlight_slugs": []
  }
}
~~~

- Se auto_same_category è true, vengono scelti fino a 3 articoli **già pubblicati** nella stessa categoria del pezzo; non vengono mostrati articoli in bozza.
- related_slugs consente di scegliere manualmente articoli correlati, in priorità rispetto alla selezione automatica.
- highlight_slugs mostra i link redazionali nella sezione **Da non perdere**, anche se appartengono a categorie diverse: serve a promuovere storie che vogliamo mettere in evidenza.
- Ogni slug viene cercato con stato publish e verificato; i link devono rimanere sullo stesso WordPress locale. Non si creano link a bozze, duplicati o siti esterni.
- Se non ci sono articoli pubblicati idonei, la sezione non appare anziché mostrare link falsi.
- Gli articoli consigliati vengono inseriti **in fondo al pezzo, dopo tutte le fotografie, le clip, l'audio e i crediti**.
- I collegamenti sono aggiornati quando si crea o aggiorna la bozza. Per aggiornarli periodicamente in articoli già online servirà una funzione dinamica nel tema/plugin, ancora non presente. Non pubblicare per testare questo componente.

## Test reale sul PC, con media originali inclusi

La patch v6 contiene un file **TEST-MULTIMEDIA-LOCALWP.cmd** e una cartella demo_assets con originali generati per il test: tre PNG, un video orizzontale MP4, un Reel verticale MP4, un WAV. Il file crea, **solo dopo conferma**, una nuova bozza intitolata "TEST PRIVATO GENZONE — Foto, video, Reel, audio e Leggi anche".

I materiali non raffigurano VIP e non contengono registrazioni di interviste: l'audio è solo un tono di prova. Verificare così l'aspetto e il funzionamento dei player senza inventare testimonianze o autorizzazioni.

Per provarli:
1. Avviare il sito LocalWP.
2. Installare completamente la patch v6, mantenendo la cartella demo_assets.
3. Aprire TEST-MULTIMEDIA-LOCALWP.cmd e inserire URL HTTPS, utente e password applicativa.
4. Confermare la creazione di UNA bozza dimostrativa con i sei media originali.
5. In WordPress → Articoli → Bozze aprire la nuova bozza e selezionare Anteprima.
6. Controllare copertina, due foto interne, video, Reel verticale, riproduzione audio e sezioni correlate. Le sezioni correlate appaiono soltanto se esistono post pubblicati idonei.
7. Per rimuovere la bozza dimostrativa, usare WordPress → Articoli → Cestino. I sei file di test restano nella Libreria Media finché non vengono eliminati separatamente.

Il comando non modifica le sette bozze editoriali, non pubblica nulla e non sincronizza il sito online. Se la bozza di test esiste già non la ricrea. Un'interruzione durante l'upload potrebbe lasciare file nella Libreria Media anche se la creazione della bozza non è completata.
