# GENZONE V18 — checklist di rilascio e collaudo (24 novembre 2026)

## Regola di sicurezza
Questa release modifica solo i componenti concordati. Non cambia il tema **Popzine**, i permalink degli articoli, le date originali, le immagini già caricate, i voti dei sondaggi o i contenuti giornalistici salvati. Non ri-pubblica i 33 articoli già esistenti.

**STATO:** codice pronto su GitHub dopo superamento dei test; il sito online cambia solo quando l'amministratore aggiorna la Suite AlterVista. Non installare plugin concorrenti o pubblicare policy con dati fittizi.

## 1. Aggiornamento WordPress — non ancora eseguito
1. In GitHub Actions aprire **GENZONE — pacchetto trasferimento Altervista** dopo l'unione su `main` e scaricare l'artefatto `GENZONE-ALTERVISTA-SUITE-V18`.
2. Estrarre lo ZIP *esterno* GitHub e individuare lo ZIP *interno* `genzone-altervista-suite-v18.zip`.
3. Prima dell'installazione: fare **backup verificabile completo** di database, media, tema, plugin, impostazioni e permalink. Conservare la versione precedente del plugin per rollback.
4. WordPress → Plugin → Aggiungi plugin → Carica plugin → ZIP interno. Confermare la sostituzione **solo** della Suite GENZONE esistente; non cancellare il tema né il database. In caso di errore, ripristinare la versione precedente.
5. Visita come amministratore → **Impostazioni → GENZONE — Social**: aggiungere soltanto URL reali dei profili ufficiali Facebook, Instagram, TikTok, Telegram, WhatsApp Channel. Gli URL assenti rimangono disabilitati, mai inventati.
6. Verificare visivamente il sito pubblico con browser desktop e smartphone, in scheda anonima e dopo aver svuotato la cache.

## 2. Check grafico e articoli esistenti (33 al 24/11)
- [ ] Titoli dei sondaggi bianchi, leggibili su sfondi scuri; opzioni e voto non alterati.
- [ ] Foto di copertina e anteprima intere, proporzionate e non deformate; controllare almeno 10 immagini diverse.
- [ ] Homepage “Ultime notizie”: **almeno 9**, se il blocco WordPress corrente usa i formati supportati (loop principale o latest-posts).
- [ ] Titolo “Ancora un po' di POP” assente; nessuno spazio vuoto aggiuntivo.
- [ ] Box EXTRA POP rimosso e Lookbook “Crea la tua moda” nel medesimo spazio *solo se trovato con sicurezza nel DOM*; altrimenti testare manualmente e mantenere layout intatto.
- [ ] Lookbook con categorie moda/beauty e nessun link Amazon fasullo o inattivo.
- [ ] POP LOVE intatta.
- [ ] Pagine Wordpress gestite “Compleanni VIP” e “Poster e wallpaper” nel cestino, menu puliti. Se non erano pagine gestite dalla suite, rimuoverle manualmente dopo backup; **non cancellare articoli delle categorie**.
- [ ] Barra Seguici e widget social mostrano i cinque social, link reali funzionanti; quelli non configurati non cliccabili.
- [ ] Box con 4 correlati sotto ciascun articolo; box 4 recenti sticky in una sidebar valida; evitare duplicazioni.
- [ ] Condivisione: Facebook, Telegram, WhatsApp e copia URL (Instagram/TikTok non offrono un vero link diretto nella condivisione web).
- [ ] Player TikTok/Instagram/YouTube pertinenti e riproducibili in-page **dove la piattaforma lo consente**; controlli manuali su desktop/mobile e privacy. Non scaricare media di altri.
- [ ] Ultime notizie e pubblicità nelle rubriche senza sovrapposizioni e senza banner segnaposto.

## 3. Cookie, privacy e pubblicità (attività BLOCCATA da dati necessari)
Al controllo REST del 24/11 risultavano **non pubblicate** `privacy-policy`, `cookie-policy` e `note-legali`. Non sostituire dati del titolare e dei fornitori con testo inventato.
- [ ] Inserire dati reali del titolare, contatto e provider; effettuare inventario dei cookie/tracker e tempi di conservazione.
- [ ] Completare e pubblicare Privacy Policy, Cookie Policy e Note legali; WordPress Impostazioni → Privacy selezionare pagina pubblicata.
- [ ] Configurare il CMP/consenso conforme, distinguendo essenziali e marketing, verificando blocco preventivo degli script non essenziali e revoca del consenso.
- [ ] AlterVista → Guadagna → Pilota automatico: configurazione/abilitazione e test su home, articoli e rubriche; **nessun codice AdSense indipendente** che confligga con il provider.
- [ ] Rimuovere i widget pubblicitari senza erogazione reale; nessun falso annuncio nel pubblico.
- [ ] Abilitare modulo Contatti soltanto dopo pagina Privacy reale e verifica invio email.

## 4. SEO e indicizzazione
- [x] Controllo REST pubblico: 33 articoli trovati, 0 segnalazioni tecniche del nostro script al 24/11.
- [x] `/wp-sitemap.xml` e `/sitemap_index.xml` accessibili e strutturati al 24/11.
- [ ] Verificare da Search Console copertura, canonical, robots.txt, rich results, Mobile UX, Core Web Vitals e pagine 404. Gli accessi privati a Search Console non sono collegati.
- [ ] Installare/configurare **un solo** SEO plugin WordPress compatibile (Yoast o Rank Math, non entrambi); se presente, il codice V18 evita di duplicare i meta-tag fallback.
- [ ] Verificare rendering reale di dati strutturati e anteprime Facebook, incluse immagini `og:image`.
- [ ] Verificare che Google indicizzi progressivamente i contenuti: nessuno strumento garantisce indicizzazione al 100%.

## 5. Automazione editoriale — 15 fasce giornaliere
**Manuale:** Actions → **GENZONE — PUBBLICA ADESSO** (`.github/workflows/genzone-publish-now.yml`).
Modalità: `check` (solo lettura), `one` (un nuovo articolo), `ready` (più dossier approvati, fino al limite giornaliero), `single` (un dossier nominato).
**Automatico:** 09:30,10:15,11:00,11:45,12:30,13:15,14:00,14:45,15:30,16:15,17:30,18:30,19:30,20:30,21:30, fuso Europe/Rome. GitHub lavora con cron UTC, per CET/CEST vi sono trigger doppi filtrati nel codice. I cron non garantiscono il minuto esatto per eventuali ritardi di GitHub.
- [x] Le nuove pubblicazioni devono usare la coda `editorial/approved/queue.json`; **inizialmente è volutamente vuota**.
- [x] Le foto devono superare la verifica diritti e le notizie le approvazioni editoriali già previste.
- [x] Slug già online saltati senza duplicare articoli, blocco dopo quota giornaliera.
- [ ] Aggiungere nuovi dossier editoriali realmente verificati alla coda, senza riciclare i 33 online; altrimenti **non usciranno 15 nuovi articoli automaticamente**.
- [ ] Provare prima `check`, poi `one` con un dossier nuovo approvato; controllare il sito prima di usare `ready`.
- [ ] Scouting V16 produce solo proposte; non ha il permesso di pubblicare automaticamente notizie non verificate.

## 6. Social, AdSense, Amazon — fase successiva al collaudo
- [ ] Facebook e Telegram: tutte le notizie con foto e link diretto, tramite account/page e bot autorizzati.
- [ ] Instagram e TikTok: solo notizie flash/virali selezionate; foto e caroselli con didascalie e CTA al link in bio `/social/`.
- [ ] WhatsApp Channel: gestione manuale finché non sarà disponibile un'integrazione ufficiale appropriata.
- [ ] AdSense: domanda di approvazione del sito dopo privacy/consenso conformi.
- [ ] Amazon Associates: solo dopo attivazione e configurazione; niente prezzi/affiliazioni inventati.

## 7. Chiusura
Prima di dichiarare **rilascio completato** occorrono: test GitHub verdi, backup ripristinabile, ZIP V18 caricato su WordPress, verifica pubblica delle 33 pagine e dei nuovi widget, privacy/cookie/dati reali, e prova di una nuova pubblicazione controllata. Se anche una sola di queste verifiche manca, indicarla come *da completare*, non come conclusa.


## Aggiornamento V18.2 — Poster, colonna articolo, pagine legali (24 novembre 2026)

### Interventi
- Rimossa **solo** la tessera grafica `a.pz-rubric-poster` della homepage del tema Popzine. Le tre tessere rimaste (Quiz, POP LOVE, Oroscopo) sono riorganizzate automaticamente senza lasciare un quarto spazio vuoto. Non sono cancellati articoli o immagini.
- Gli articoli possiedono già `.pz-article-aside`: V18.2 inserisce nella **vera** colonna destra quattro ultime notizie (con foto e orario relativo), un sondaggio reale, icone social, rubriche e lo slot pubblicitario soltanto se realmente configurato. Nessun banner finto.
- Sui telefoni la colonna viene dopo il contenuto anziché sparire. Desktop: colonna sticky contenuta all'interno della griglia degli articoli, senza invadere il footer.
- A fine articolo rimangono quattro box “Potrebbe interessarti anche”; estesi inoltre alle principali pagine editoriali/rubriche.
- Le vecchie pagine Privacy, Cookie e Note legali NON vengono automaticamente pubblicate con dati inventati. Una nuova schermata consente di completarli in modo controllato.

### Pagine legali: procedura protetta
1. Bacheca WordPress → **Impostazioni → GENZONE — Pagine legali**.
2. Compilare tutte le informazioni reali: titolare, sede/recapito, email, finalità e basi giuridiche, tempi conservazione, fornitori/trasferimenti, inventario cookie con nomi e durate, gestore consenso e modalità di revoca.
3. Non contrassegnare pubblicazione prima di avere verificato le impostazioni del CMP e l'inventario dei servizi. Il sito pubblico segnala ancora `self.__tcfapi is not a function`, che deve essere corretto nella configurazione AlterVista/consenso e NON nascosto con patch JavaScript.
4. Salvare come bozza finché mancano informazioni. Quando tutto è verificato, selezionare **Pubblica le tre pagine** e la conferma esplicita, quindi salvare.
5. Verificare in navigazione anonima `/privacy-policy/`, `/cookie-policy/`, `/note-legali/`. Il wizard imposta anche l'opzione privacy WordPress quando la pagina Privacy viene pubblicata.
6. Una revisione legale rimane responsabilità del titolare; il wizard non garantisce di per sé la conformità GDPR.

### Test dopo installazione
- [ ] Desktop: nessun box “COLLEZIONA POSTER”; tre tessere nella riga rubriche senza spazi vuoti.
- [ ] Smartphone: le stesse tre tessere distribuite correttamente senza scroll orizzontale.
- [ ] Ogni articolo: sidebar completa “Ultime notizie”, sondaggio, social, rubriche; nessun annuncio vuoto; barra “Seguici” senza duplicati.
- [ ] Ogni articolo: quattro correlati visibili con fotografie funzionanti. Aprire almeno una notizia Gossip, una Reality e una Amore/Tech.
- [ ] Archivio post invariato; nessuna URL articolo cambiata; nessun contenuto cancellato.
- [ ] Le tre pagine legali restano bozze finché il titolare non completa la configurazione.


## V18.3 — Amazon Associates e Google AdSense automatico

**Situazione confermata dal titolare (24 novembre 2026):** Amazon Associates è già collegato nel pannello AlterVista; il tema Popzine è segnalato come non compatibile con Pilota Automatico; le inserzioni AdSense sono state impostate in modalità automatica nel pannello Google. Il sito resta soggetto ad approvazione AdSense e consenso cookie; non affermare che gli annunci vengano già erogati.

### Prima installazione
1. Scaricare l'artefatto `GENZONE-ALTERVISTA-SUITE-V18-3` da GitHub Actions `GENZONE — pacchetto trasferimento Altervista` dopo la compilazione su `main`. Aprire il ZIP esterno e caricare in WordPress il ZIP interno `genzone-altervista-suite-v18-3.zip`, dopo backup di database/tema/plugin.
2. Aprire **Guadagna → Programma Affiliazione Amazon → Cerca**; generare un link a un prodotto pertinente e usare **Copia link**, NON il pulsante **Acquista** (può usare un tag temporaneo AlterVista).
3. Aprire WordPress → **Impostazioni → GENZONE — Amazon**. Incollare il link affiliato così generato (oppure il medesimo `Tracking ID` già collegato su AlterVista) e spuntare **Attiva collegamenti automatici contestuali**.
4. Salvare. Il plugin estrae l'ID dal link AlterVista in modo sicuro e lo usa in tutti i collegamenti contestuali; respinge URL estranei, tag di prova AlterVista, input malformati. **Non richiede di ricollegare l'account Amazon**.
5. La schermata amministrativa presenta anche l'anteprima degli articoli pubblicati idonei e dei prodotti suggeriti. Non sono modificati permanentemente i 33 articoli già online.

### Regole di monetizzazione sicure
- Un massimo di **2 ricerche/prodotti pertinenti per articolo** in una scheda ben distinta, **solo** quando il vero tag è attivo.
- Sono supportati già oggi: articoli moda (cappotti, maglieria, outfit), beauty (ombretti e smalti), regali Natale, BookTok/Fourth Wing, articoli dedicati a Nintendo Switch 2 e PlayStation 5.
- No link automatici su gossip generico, reality, amore/relazioni, attualità o eventi gratuiti senza prodotti concreti; niente nuovi contenuti inventati.
- Le schede per **prodotti non verificati uno a uno** rimandano a una **ricerca Amazon**, con dicitura **“Cerca su Amazon”**, NON a una pagina prodotto specifica e NON a una falsa promessa di prezzo/disponibilità.
- Un esempio di **prodotto specifico verificato** è Nintendo Switch 2 con ASIN B0F2J4SYJ2; il link è diretto alla pagina prodotto Amazon.it.
- Non includere prezzi, sconti, recensioni, loghi e immagini prodotto non autorizzati dalle API Amazon o dall'integrazione ufficiale AlterVista.
- I link con tracking sono `rel="nofollow sponsored noopener noreferrer"` e sono accompagnati da disclosure Amazon. Se l'articolo contiene già link Amazon creati dal pannello AlterVista, **non aggiungere un altro box automatico**.
- Il titolare può disattivare la funzione globale dalla stessa schermata; per il singolo articolo usare il meta `_gz183_disable_amazon=yes`.
- Il widget **Crea la tua moda** mantiene il layout e le due fotografie editoriali; aggiunge **SHOP THE LOOK** con quattro schede interattive **Streetwear/Cozy/Party/Beauty** e due ricerche pertinenti per stile.
- Le pagine legali devono includere disclosure affiliazione e cookie/tracker presenti, previa verifica del titolare.
- **AdSense**: nessuno script, codice, banner manuale o inserimento `gz_ad_slot` in più. Le posizioni sono gestite in Google AdSense Auto ads tramite l'integrazione autorizzata AlterVista, dopo approvazione Google. Non aggiungere file `ads.txt` concorrenti.
- Modello compatibile con Google AdSense Auto ads ma **non** con Pilota automatico: non affidarsi al suo auto-placement nel tema Popzine.

### Verifiche dopo configurazione
- [ ] WordPress → Impostazioni → GENZONE — Amazon: stato *Pronto per creare link affiliati*.
- [ ] Articolo moda: una sola scheda Amazon con collegamenti pertinenti, disclosure, link con tag corretto.
- [ ] Articolo Nintendo Switch 2: prodotto con link diretto e tag corretto; non verificare acquistando tramite il proprio link.
- [ ] Articolo gossip: nessuna scheda Amazon.
- [ ] Homepage desktop/mobile: lookbook con SHOP THE LOOK; quattro tab con tastiera/click, nomi e query diversi per ogni stile.
- [ ] Nessuna doppia pubblicità o banner vuoto; posizione AdSense esclusivamente gestita dal provider esterno.
- [ ] Verificare consenso cookie e privacy prima dell'erogazione di script non essenziali.
- [ ] Eseguire audit pubblico GitHub: articoli con link Amazon tracciati, nessun link rotto, nessuna modifica ai permalink.


## GENZONE V18.4 — Link Amazon nel corpo articolo

- Mantiene l'affiliazione attiva con il tracking ID gia configurato (non viene modificato).
- Inserisce una mini scheda Amazon **subito dopo il paragrafo** che contiene un riferimento testuale riconoscibile al prodotto specifico.
- Quando due prodotti sono menzionati in paragrafi distinti, crea due schede separate (massimo due link per articolo); se sono nello stesso paragrafo, li raggruppa nello stesso box.
- Se manca un riferimento sufficientemente preciso nel testo, mostra i suggerimenti rimanenti **alla fine del corpo dell'articolo**, prima del blocco di condivisione e delle notizie correlate.
- Non inserisce box dentro citazioni, elenchi, didascalie, tabelle e player; non modifica il testo originale e non duplica link Amazon inseriti manualmente.
- Nessuna migrazione database, riscrittura dei 33 articoli, modifica dei permalink o cambio del tema.
- Rilascio: pacchetto WordPress interno genzone-altervista-suite-v18-4.zip dall'artefatto GENZONE-ALTERVISTA-SUITE-V18-4. La sola modifica su GitHub non aggiorna il sito: occorre sostituire la Suite da WordPress dopo backup.
- Test post installazione: aprire un articolo Moda con due prodotti separati, uno Beauty e uno Regali, verificare il tag Amazon salvato, l'assenza di duplicati e la posizione del box prima di "Potrebbe interessarti anche".


## GENZONE V18.5 — audit categoria Reality, player social e AdSense

- Il controllo pubblico eseguito il 24/11/2026 rileva 33 articoli, 0 assegnati a `reality-talent` (categoria reale esistente).
- La pagina Reality/Talent aggrega **senza duplicare e senza spostare articoli nel database** i post già pubblicati che riguardano esattamente Grande Fratello, Amici televisivo, Sanremo Giovani e altri programmi esplicitamente elencati nel codice. Gli altri argomenti Gossip/Musica rimangono esclusi.
- L'archivio mostrerà automaticamente le future notizie realmente pubblicate nella categoria `reality-talent`; non promettere nuove pubblicazioni quando `editorial/approved/queue.json` è vuoto.
- Audit pubblico permanente, solo lettura: `.github/workflows/genzone-reality-social-ads-audit.yml` e `scripts/genzone_reality_social_ads_audit.py`; conserva report JSON e non modifica il sito.
- Risultato del controllo social: JavaScript `article-media.js` disponibile, ma 0 `data-gzmedia-embed` nei 33 post: servono URL reali, media verificati e dati dell'autore. Non creare Reel fittizi o attribuire video a soggetti sbagliati.
- File `ads.txt` esistente (HTTP 200, 890 righe venditore, 45 righe Google), ma l'ID presente nello script audit `pub-7248850124367665` NON figura tra le righe Google. Prima verificare che corrisponda all'ID attuale dell'account; su AlterVista non sovrascrivere ads.txt gestito dall'hosting. Seguire la procedura AlterVista/Google dopo verifica dell'account.
- Suite interna `genzone-altervista-suite-v18-5.zip` disponibile dopo build verde, da sostituire manualmente (backup + verifica sezione Reality); nessuna modifica automatica sul sito.


## V18.6 — solo Crea la tua Moda nella sidebar, 24 novembre 2026

- Rimuove esclusivamente le vecchie quattro schede moda locali (Streetwear/Cozy/Party/Beauty) e la sottosezione ispirazioni editoriali dal widget della homepage.
- Mantiene il componente interattivo già chiamato SHOP THE LOOK (quattro tab Streetwear, Cozy, Party e Beauty, 8 ricerche totali), ora rinominato **Crea la tua Moda ✦**. Una sola intestazione e un solo riquadro, senza doppio bordo.
- I link della sezione moda sono generati usando le impostazioni Amazon esistenti, ma SOLO se il tag salvato coincide esattamente con `lavocdelweb-21`, il tag confermato dal titolare. Non viene scritto un secondo tracking ID nelle opzioni.
- Se il tracking ID è errato, assente o l'affiliazione è disattivata, i link moda non vengono mostrati (messaggio neutro), evitando entrate per altri tag, incluso il tag di prova AlterVista `gz-blog-21`.
- Nessuna modifica ai link contestuali Amazon degli articoli, ai 33 post pubblicati, alle rubriche, al tema originale o agli URL, al sistema AdSense o ai file `ads.txt`.
- L'ID publisher AdSense è stato confermato come `pub-7248850124367665`. L'ultimo audit pubblico segnala ancora assenza della riga nel file `ads.txt` servito da AlterVista; non tentare di sovrascrivere il file gestito dalla piattaforma. Richiedere a AlterVista verifica dell'account collegato e della riga corretta.
- Installazione manuale, dopo backup, dello ZIP interno `genzone-altervista-suite-v18-6.zip` estratto dall'artefatto `GENZONE-ALTERVISTA-SUITE-V18-6`; svuotare le cache del sito/browser e verificare i link nel widget pubblico.


## V18.7 — pagine legali blog personale e privacy del titolare

- Il titolare ha confermato: GENZONE è un **blog personale indipendente**, gestito da persona privata e **non una testata giornalistica registrata**.
- Nel modulo `Impostazioni → GENZONE — Pagine legali` il recapito postale/professionale diventa **facoltativo**; non richiedere né pubblicare il domicilio privato per il solo fatto di gestire un blog. Non inventare indirizzi di sede legale.
- Rimangono campi obbligatori **identità reale**, **email valida per privacy e rettifiche**, **finalità/basi giuridiche**, **conservazione**, **fornitori e trasferimenti**, **inventario effettivo dei cookie e tracker**, **sistema di consenso e revoca**. La funzione `gz18_legal_complete()` conserva questi controlli.
- Nessuna pagina è pubblicata o aggiornata automaticamente. Il pulsante esistente permette di salvare **solo bozze**, oppure pubblicare tutte e tre le pagine soltanto dopo compilazione e conferma esplicita. Le pagine personalizzate dal proprietario non vengono sovrascritte.
- Le **Note legali** descrivono con chiarezza il blog indipendente e la mancanza di registrazione giornalistica, ma non dichiarano una periodicità che non sia stata effettivamente verificata.
- Cookie: non dare per attivo AdSense, ancora bloccato dal requisito visite AlterVista. Confrontare servizio e banner effettivi; cookie tecnici richiedono informativa, tracker non tecnici richiedono, ove applicabile, consenso preventivo e revocabile.
- La presenza del wizard non costituisce una certificazione legale: serve verifica effettiva del comportamento del browser e dei servizi; consigliata revisione professionale per casi complessi.
- I 33 post pubblicati, il tema, widget Amazon, link con `lavocdelweb-21`, SEO, file `ads.txt` e le impostazioni di collegamento AdSense non vengono modificati.


## V18.8 — Pubblicazione assistita delle due informative già esistenti (25/11/2026)

Il titolare chiede la correzione dei testi di Privacy/Cookie e la pubblicazione, preservando la pagina Note legali già personalizzata e pubblicata.

**Procedura di rilascio:** installare il nuovo ZIP `GENZONE-ALTERVISTA-SUITE-V18-8` (backup prima). Aprire in WordPress `Impostazioni → GENZONE — Pubblica Privacy/Cookie` e premere una volta `Applica testi corretti e pubblica Privacy e Cookie` dopo la spunta consapevole. Solo l'amministratore WordPress autenticato può avviare l'operazione; controlli nonce, dominio, pagina esistente gestita, validità di titolare/email e stato bozza. Non è prevista pubblicazione automatica all'installazione, né uso di credenziali WordPress in GitHub.

Il pulsante aggiorna **solo le due pagine esistenti** `privacy-policy` e `cookie-policy`, mantenendo ID e URL, e imposta la privacy come pagina predefinita WordPress. La pagina `note-legali` già pubblicata **non viene modificata**, così come i 33 articoli, il tema Popzine, Amazon e AdSense. Anche il vecchio pulsante del wizard V18.7 non può più sovrascrivere pagine già pubblicate.

I testi V18.8 usano HTML nativo e nome/email recuperati esclusivamente dalle opzioni del sito: niente identità reale o email personali hardcoded nel repository. Il testo pubblicato **dichiara esplicitamente** che l'inventario dei cookie e i test di consenso non sono ancora completi, e non dichiara AdSense già operativo. Questa pubblicazione NON certifica la conformità GDPR.

Verifiche immediatamente successive: aprire in anonimo `/privacy-policy/`, `/cookie-policy/`, `/note-legali/`, verificare titoli, link e stato HTTP 200; selezione privacy in Impostazioni → Privacy; compilare l'inventario reale (nome, fornitore, finalità, durata) ed eseguire test CMP/blocco preventivo Instagram/TikTok. Solo allora completare la CMP Google in AdSense → Privacy e messaggi e verificare visualizzazione banner. AlterVista non consente ancora il collegamento AdSense finché il traffico è insufficiente.


## V18.8.1 — Correzione ZIP incompleto (25/11/2026)

V18.8.0 aveva dichiarato il modulo `genzone-v18-8-legal-finalize.php` nel loader del plugin ma non nel comando `cp` dello ZIP né nell'elenco elaborato da `build_altervista_plugin.py`. Correzione: incluso nel pacchetto, intestazione sorgente coerente con la sanitizzazione, e smoke test CI che verifica che il modulo compaia nell'archivio installabile. La V18.8.1 sostituisce V18.8.0 senza modificare il sito automaticamente. Le pagine vengono pubblicate solo su azione dell'amministratore dalla schermata dedicata.
