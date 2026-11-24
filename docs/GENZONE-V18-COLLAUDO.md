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
