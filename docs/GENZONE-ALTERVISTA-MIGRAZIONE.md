# GENZONE — Preparazione trasferimento LocalWP → Altervista → Aruba

Destinazione esatta prevista: **https://genzone.altervista.org**.  
Origine: **http://genzone-test.local**, LocalWP (Windows).  
Tema: **Popzine personalizzato**, ora versionato in `wordpress/themes/popzine/`.

**Aggiornamento 1 dicembre 2026:** il tema 0.9.8 e il relativo workflow di pacchettizzazione sono nel repository. Per la rimozione del riquadro community vedere [note di aggiornamento](genzone-theme-0.9.8.md). Le sezioni seguenti descrivono il piano di migrazione originale, non lo stato corrente della produzione.

## Stato dell'allestimento

Il repository genera il plugin standard **GENZONE — Suite magazine per Altervista**, installabile dal pannello **Plugin → Aggiungi nuovo → Carica plugin**. La Suite include:
- modulo GENZONE sondaggi e contenuti social, con risultati di voti realmente registrati;
- Quiz del giorno, Oroscopo, Compleanni, cinque Poster/Wallpaper originali;
- POP LOVE, POP BATTLE, Love Match e aree pubblicitarie vuote finché non vengono configurate;
- integrazione foto/licenze/crediti e player ufficiali YouTube, Vimeo, TikTok, Instagram a clic (i servizi esterni possono negare l'incorporamento);
- shortcode Amazon per prodotti realmente pertinenti con disclosure, **senza prezzi o sconti inventati**;
- stile articolo con sottolineature fucsia, evidenziazioni lime, sottotitoli, grafica responsive e data relativa di pubblicazione;
- schermata **Strumenti → GENZONE — Migrazione** per verificare il tema Popzine, l'HTTPS, gli upload e i moduli attivi;
- schermata **Strumenti → GENZONE — Allestimento** con pulsante per creare **23 pagine** (20 pubbliche e 3 bozze legali), categorie, menu e widget senza sovrascrivere contenuti preesistenti.

### Pagine che l'allestimento crea

| Pagina | Contenuto |
|---|---|
| GENZONE Magazine | Homepage con notizie reali, sezioni, POP LOVE, rubriche e widget |
| Ultime notizie | Archivio cronologico e tempo trascorso dalla pubblicazione |
| Gossip e VIP | Notizie dei personaggi, coppie e gossip |
| Reality e talent | Amici, reality, talent e TV |
| Creator e social | Creator e fenomeni social |
| Musica pop | Artisti, concerti e musica |
| TV e serie | Notizie su programmi, film e serie |
| Trend e viral | Tendenze e fenomeni social |
| Moda e beauty | Due categorie in un unico archivio |
| Gaming e tech | Videogiochi e cultura digitale |
| Cuori e consigli | Consigli originali su relazioni, confini e ghosting |
| Community GENZONE | Sondaggi effettivi e stato dei canali social |
| POP LOVE | Coppie, storie d'amore VIP, Love Match |
| Quiz del giorno | Quiz interattivo |
| Oroscopo e Love Match | Oroscopo e compatibilità ludica |
| Poster e Wallpaper | Cinque grafiche originali scaricabili |
| Compleanni dei VIP | Ricerca dei compleanni presenti nell'archivio verificato |
| Sondaggi POP | Sondaggi con voti realmente espressi |
| Chi siamo | Presentazione editoriale e metodo sulle fonti |
| Contatti | Modulo attivabile dopo informativa privacy, configurazione email e test consegna |
| Privacy Policy | **Bozza** da completare con dati del titolare, fornitori e finalità effettive |
| Cookie Policy | **Bozza** da completare in base ai cookie/servizi realmente attivi |
| Note legali | **Bozza** da completare e verificare |

I contenuti editoriali non sono finti: se non esistono notizie approvate, i riquadri rimangono informativi. L'allestimento non pubblica **alcun** articolo di gossip e non certifica la completezza legale dei testi.

### Widget, navigazione e categorie

- 17 categorie, incluse Gossip, Reality, Creator, Musica, Quiz, Oroscopo, Compleanni e Poster.
- Menu principale e menu footer: vengono collegati **solo** ai punti del tema non già occupati da un altro menu.
- Tre widget GENZONE: **Ultime notizie**, **Sondaggio POP**, **Esplora rubriche**. Possono essere visualizzati con `[gzav_widget_area]`.
- Sono presenti quattro aree pubblicitarie dei moduli esistenti; restano vuote finché non si attiva un circuito autorizzato.
- **Impostare una homepage statica è una scelta esplicita** nella schermata di allestimento; non sovrascrive la homepage attuale.

## 1. Durante l'attesa di Altervista

Da **LocalWP** avvia il sito `genzone-test`, quindi usa il comando **Export** dell'app per creare una copia completa. Archivia lo ZIP **solo sul PC**: il backup comprende database e file e può contenere configurazioni riservate.

La copia originale del tema **Popzine personalizzato** si trovava qui:
`Local Sites/genzone-test/app/public/wp-content/themes/popzine`.

Non caricarti il backup privato nel repository GitHub. Non installare lo ZIP LocalWP dalla schermata «Carica plugin»: è un backup completo, non un plugin.

## 2. Quando Altervista è operativo

1. Controllare di avere **Hosting con File Manager**, e non un account WordPress gestito con limitazioni differenti.
2. Assicurarsi che `https://genzone.altervista.org` funzioni e WordPress sia installato; aprire `https://genzone.altervista.org/wp-admin/`.
3. Eseguire prima un backup del sito nuovo.
4. Trasferire il **tema Popzine**, e se si vuole conservare il sito precedente, il database, le immagini, le pagine, i menu e le opzioni con una migrazione WordPress compatibile con il piano. **L'artefatto della Suite non include il tema né il database locale. Il tema dispone ora del pacchetto separato `GENZONE-TEMA-0.9.8`.**
5. La migrazione deve sostituire correttamente gli URL `genzone-test.local` con `genzone.altervista.org`, preservando i valori PHP serializzati. Non eseguire sostituzioni manuali nel dump SQL.
6. Installare la **Suite GENZONE** dalla bacheca WordPress. La Suite evita la ridefinizione delle funzioni che fossero già attive come MU-plugin da una migrazione completa.
7. Aprire **Strumenti → GENZONE — Migrazione** e correggere tutti gli errori segnalati.
8. Aprire **Strumenti → GENZONE — Allestimento** e cliccare il pulsante **PREPARA PAGINE, MENU, CATEGORIE E WIDGET**. È idempotente: non duplica e non sovrascrive pagine già esistenti.
9. Controllare menu, homepage e almeno una pagina per rubrica, sia desktop che mobile. Attivare la homepage GENZONE solo se serve e se non esiste già una homepage Popzine funzionante.
10. Personalizzare e pubblicare privacy, cookie e note legali dopo verifica delle informazioni reali. Configurare l'informativa nella schermata **Impostazioni → Privacy**.
11. Provare la consegna di email dal server. Attivare il modulo contatti solo dopo aver configurato la privacy.
12. Solo dopo: valutare plugin esterni **backup (es. UpdraftPlus), SEO (es. Yoast o Rank Math, non entrambi), cookie/consenso (es. Complianz), sicurezza** in base ai limiti reali del piano. Non attivare servizi esterni, Google Login, newsletter o pubblicità senza account e consensi.

## 3. Media e pubblicazione: verifica separata

La Suite rende disponibili i **componenti** per immagini e video, ma non possiede le fotografie dei VIP né le licenze di terzi; non può fare apparire 15 articoli completi da sola.

La redazione GitHub attuale raccoglie e seleziona notizie (fino a 180 candidate per ciclo) ma non è un publisher che pubblica da solo 15 articoli completi sul sito online. Per andare in produzione serviranno la connessione autenticata di scrittura WordPress, media autorizzati e il controllo effettivo dei player.

Non si devono importare i 15 vecchi articoli dimostrativi senza le media clearance richieste.

## 4. Successivo trasferimento ad Aruba

Conservare il dominio `.altervista.org` per i test, un backup WordPress completo e un elenco dei plugin attivi. Quando GENZONE sarà stabilizzato, scegliere l'hosting Aruba compatibile, effettuare una migrazione WordPress completa, ricontrollare URL, HTTPS, media, WordPress cron, menu, plugin e consenso cookie. La Suite attuale **è esplicitamente limitata a LocalWP e a genzone.altervista.org**; prima di spostarsi sul dominio Aruba bisognerà autorizzare il nuovo dominio nella configurazione GENZONE e generare un nuovo pacchetto. Non impostare DNS o acquistare un dominio prima della verifica.

## Limiti e trasparenza

Le funzioni del plugin sono testate in CI e sono pronte per l'installazione, ma **non ancora installate né provate sul vero Altervista**, che è in fase di attivazione. Il layout identico al Popzine locale non si può garantire senza i file del tema e la migrazione del database. Un account esterno non può essere configurato senza credenziali e approvazione del proprietario.
