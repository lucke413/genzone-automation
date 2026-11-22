# GENZONE — Radar fonti a 360° (22 novembre 2026)

## Obiettivo
Monitorare tutte le 11 rubriche e relativi temi: Trend & Viral, People & Gossip, Musica, Cinema & TV, Moda, Beauty, Lifestyle, Amore & Vita, Game & Tech, Manga & Libri, Quiz & Curiosità. La configurazione dei temi è in `config/topic_coverage.json`. Questi temi **non** equivalgono alle sottocategorie WordPress: si dovranno leggere ID e slug reali dal LocalWP prima dell'assegnazione automatica.

## Fonti web
- **Gen Z, TikTok e creator:** Webboh.
- **Amore, dating, moda, beauty e oroscopo:** Cosmopolitan Italia, nss G-Club, Freeda, Vanity Fair, Grazia, Elle.
- **Pop e talent:** Ginger Generation, Rockol, Billboard Italia.
- **Reality e gossip:** Fanpage Gossip, Biccy, Isa e Chia.
- **Videogiochi e tecnologia:** Multiplayer.it.
- **Manga, anime, fumetti:** AnimeClick.
- **Curiosità:** Focus; per quiz e oroscopo i testi GENZONE devono essere originali e dichiarare la natura ludica del contenuto.

Gli indirizzi, le rubriche, i metodi di accesso e il livello di rischio sono in `config/source_catalog.json`.
Sono stati aggiunti **undici endpoint RSS** candidati alla raccolta di metadati: Webboh, Biccy, Isa e Chia, Ginger Generation, Fanpage Gossip, Multiplayer.it, Cosmopolitan Italia, Elle Italia, Grazia, AnimeClick e Focus, oltre ai sei già presenti. Sono stati verificati nei workflow del 22/11/2026: primo test 12/12 feed senza errori, 23 segnalazioni; successivamente 16/16 e 17/17 feed senza errori, 24 segnalazioni selezionate. Le categorie effettivamente popolate variano da run a run; una categoria senza notizie pertinenti non viene riempita artificialmente. I feed che falliscono dovranno risultare in `report.json.source_errors`. Alcuni siti possono vietare riusi commerciali: la raccolta è limitata a titoli, URL e date per uso editoriale interno, non ripubblicazione.

## Social e influencer
La `config/social_watchlist.json` ora include:
- Webboh IG e TikTok; l'account TikTok indicato nei contatti del sito Webboh è `@webbohit`, mentre il nome `@webboh.it` appare in altri riferimenti e **va ricontrollato**.
- nss G-Club, Cosmopolitan Italia, Freeda.
- Deianira Marzano, Amedeo Venza e pagine di gossip TikTok (segnali potenzialmente non verificati: niente pubblicazione automatica di Stories, messaggi anonimi o montaggi privi della fonte originale).
- Oroscopo Disagiato, Lumpa e Miss Webboh (idee di rubriche pop, non informazione scientifica).

I profili non confermati sono marcati `user_supplied_pending_account_check` o `pending_handle_confirmation`. Non avviare monitoraggio automatico o costruire nuovi handle senza conferma. Niente scraping di post privati, Stories o contenuti rimossi. Per le piattaforme social serve uso manuale o di API ufficiali autorizzate.

## Regole editoriali
1. **Scoperta:** un titolo, un feed o un reel è una pista editoriale, non prova di un fatto.
2. **Verifica:** per relazioni, tradimenti, accuse, litigi e reputazione verificare fonte primaria e dichiarazioni pubbliche autentiche, con controllo del contesto. Evitare notizie sulla vita privata di minori.
3. **Originalità:** scrivere testo nuovo con informazioni aggiuntive, analisi e attribuzione; mai tradurre/parafrasare automaticamente un articolo completo.
4. **Media:** nessun download di immagini o video altrui senza diritti; incorporamento soltanto mediante player ufficiale se permesso, con controllo privacy e caricamento dopo consenso/click.
5. **Autopubblicazione:** massimo **6 al giorno**, ma nessun obbligo di riempire gli slot. Solo articoli completamente approvati. Un rumor senza conferma resta in revisione.
6. **Diversità:** ogni giorno diversificare le categorie e le fonti; evitare che People & Gossip domini l'intera homepage. Conservare l'archivio.
7. **Freschezza:** mostrare l'età della notizia solo calcolata dalla vera data di pubblicazione WordPress; non attribuire una data più recente a contenuti vecchi.

## Stato operativo
- `newsroom-collect.yml` esegue soltanto il monitoraggio dei feed RSS: **non scrive articoli**.
- `social_watchlist.json` è un radar di ricerca: non abilita una lettura automatica da Instagram/TikTok.
- `config/source_catalog.json` è un catalogo per scelte future e verifica: i siti non RSS non sono ancora integrati in un monitoraggio automatico.
- `scripts/localwp_publish.py` richiede articoli già approvati, credenziali WordPress LocalWP e collaudo sul PC; la sola presenza di fonti **non** genera né pubblica articoli.
- Aggiungere ulteriori fonti solo quando accertati URL, accesso lecito, classificazione e performance del feed.

## Come controllare il prossimo run
GitHub → Actions → Raccolta editoriale Gen-Zone → ultimo run → Artifacts → `genzone-segnalazioni-da-revisionare` → `report.json`. Controllare `fetched_sources`, `source_errors`, `categories`, `selected`, e leggere `da_revisionare.md`. Se feed vecchi o senza date, non forzare la pubblicazione.
