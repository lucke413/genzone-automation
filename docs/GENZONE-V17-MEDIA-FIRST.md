# GENZONE V17 — Redazione a bacino largo, media-first

## Linea editoriale

GENZONE cerca di catturare **l'energia dei magazine italiani per la Gen Z**, come Webboh: protagonisti noti, gossip verificato, Amici, reality, programmi, creator, flirt e coppie, nuove dichiarazioni, trend realmente rilevanti, sondaggi, quiz e oroscopo. Il riferimento riguarda la grammatica editoriale, **non** la riproduzione di pagine, articoli, immagini, marchio, CSS e altri elementi protetti.

I titoli devono far capire subito **chi** e **che cosa è successo**, senza clickbait con una risposta inesistente. Le frasi importanti possono essere marcate dall'autore con **grassetto**, evidenziatore e sottotitoli; il tema GENZONE aggiunge sottolineature fucsia e highlights lime. Non sottolineare ogni riga: 2–4 passaggi rilevanti per testo.

## Ricerca: ampliare molto, poi scegliere

1. Acquisire i metadati delle fonti RSS già configurate in `config/feeds.json`, **tutte**, non solo i feed di tre o quattro siti. Nessuna lista fissa che assegna una fonte esclusiva a una rubrica: ogni notizia va classificata per il suo contenuto.
2. **Fino a 180 segnalazioni candidate** per ciclo; non 15 notizie preimpostate. Gli RSS e la finestra temporale possono restituirne anche molte meno, e non si inventano notizie per raggiungere una quota.
3. Priorità editoriale a VIP, gossip, personaggi, reality, coppie, creator, programmi e musica; il resto resta candidato se pertinente.
4. Fase esplorativa: fino a 70 pagine sorgenti vengono controllate per metadati `og:image` e link espliciti a post YouTube, Vimeo, Instagram e TikTok. L'estrazione **non** copia contenuti e non dimostra automaticamente che le foto siano utilizzabili.
5. Foto reali: soggetto e licenza controllati, immagine salvata nella Libreria Media di WordPress con attribuzione. Occorre una fotografia di copertina verificata, pertinente alla notizia.
6. Interno articolo: ulteriore fotografia autorizzata **oppure** video/Reel ufficiale pertinente, **già provato come riproducibile all'interno di LocalWP**. Un link esterno o una miniatura `og:image` non soddisfa questa regola.
7. L'articolo viene candidato alla pubblicazione solo dopo revisione delle fonti primarie, diritti, pertinenza, autenticità e originalità. Altrimenti resta in coda e si passa a un'altra notizia.
8. I 15 finali sono un **obiettivo**, non una garanzia: se soltanto 7 notizie hanno media verificati e testo originale, ne escono 7, non 15 con immagini generiche.

## Cosa fanno davvero gli script

- `scripts/newsroom.py --pool-limit 180 --per-category-limit 30`: raccolta ampia di segnalazioni recenti.
- `scripts/v16_select_news.py`: classifica tutte le segnalazioni, dando priorità al mondo pop.
- `scripts/v17_media_recon.py`: **ricognizione**, fino a 70 pagine sorgente; cerca media candidati, senza autorizzarne l'uso.
- `scripts/v17_media_gate.py`: decide se un dossier è **davvero pronto** in base a prove documentate di licenza/identità, presenza di copertina autentica e seconda risorsa visiva effettivamente utilizzabile, più approvazione editoriale. Senza dossier di approvazione non promuove nessuna segnalazione.
- `wordpress/mu-plugins/genzone-v17-magazine-style.php`: tipografia GENZONE per articoli con grassetti sottolineati fucsia, highlight lime, H2 dinamici, citazioni e player responsive.
- `.github/workflows/genzone-v16-newsroom.yml`: esegue il processo due volte al giorno, pubblica report interni come artifact, **non pubblica** direttamente su LocalWP.

## Limiti non negoziabili

La ricerca RSS non è una scansione illimitata di Internet: può fallire o mancare una fonte per limiti, blocchi o feed non accessibili. Se serve aggiungere testate/feed, vanno controllate condizioni di accesso e formato. I collegamenti ai video di TV e giornali non garantiscono un player embeddabile; non usare iframe arbitrari o aggirare le limitazioni della piattaforma. I link ufficiali Instagram e TikTok possono avere politiche di accesso, cookie o restrizioni tecniche. La sola esistenza di una foto in una pagina non conferisce diritto a scaricarla e ripubblicarla.

**Stato attuale:** scouting ampio e filtro media-first implementati e sottoposti a test offline. Raccolta, diritti e riproduzione media per singole notizie richiedono ancora la verifica puntuale. Nessuno deve dichiarare 15 articoli pubblicati solo perché il workflow produce un dossier.
