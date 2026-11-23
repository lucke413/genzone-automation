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
