# Gen-Zone — Raccolta editoriale v0.2

## Cosa funziona
- Raccolta RSS **due volte al giorno** (07:19 e 14:19 UTC; non sono orari locali fissi) e lancio manuale.
- Controlli per rubriche: Trend & Viral, People & Gossip, Musica, Cinema & TV, Moda, Beauty, Lifestyle, Amore & Vita, Game & Tech, Manga & Libri, Quiz & Curiosità.
- Scarta link non HTTPS / fuori dominio, titoli senza data e notizie più vecchie di 96 ore.
- Riduce duplicati nell'esecuzione e tra esecuzioni leggendo lo storico dell'ultimo artefatto (conservato 7 giorni).
- Produce una **lista privata di segnalazioni con fonte** e check-list; non scrive articoli.
- Senza chiamate AI, senza accesso WordPress, senza segreti, senza pubblicazione.

## Fonti iniziali
I feed iniziali di RaiNews, Artribune e Fanpage sono stati ampliati con portali Gen Z, gossip, gaming, moda e manga. La lista operativa è in `config/feeds.json`; il catalogo web/social (che include anche fonti solo manuali) è in `config/source_catalog.json` e `config/social_watchlist.json`. Il primo test con 12 feed ha dato 0 errori e 23 segnalazioni selezionate; altri quattro feed sono in verifica. Per la mappa completa vedere `docs/RADAR_FONTI_360.md`. La presenza in un feed NON conferisce licenza a riprodurre articoli, immagini, estratti, marchi o fotografie. Si salvano solo metadati essenziali e collegamenti **all'interno degli artefatti privati GitHub**, per uso di ricerca editoriale.

I feed possono cambiare indirizzo, smettere di funzionare o imporre condizioni differenti: verificare periodicamente licenze e risposte. Non usare ANSA RSS nel programma senza autorizzazione espressa per l'uso commerciale.

## Come aprire un dossier
GitHub → Actions → «Raccolta editoriale Gen-Zone» → ultima esecuzione → Artefatti → «genzone-segnalazioni-da-revisionare». Apri il file da_revisionare.md. Se una fonte è irraggiungibile, report.json segnala il problema.

## Limiti dichiarati
- Classificazione per parole chiave: può sbagliare, e alcune rubriche potrebbero rimanere vuote.
- Non esiste ancora fact checking automatico, estrazione testi completi o generazione AI.
- Le segnalazioni NON sono articoli pronti. La redazione verifica ogni fatto e lo riscrive in modo originale.
- L'interruzione dei feed può produrre zero candidature senza errore del job: leggere sempre report.json.
- Le quote gratuite GitHub dipendono dal piano e dal consumo effettivo dell'account, incluse altre automazioni.
- L'artefatto di storico è mantenuto 7 giorni: se si interrompono le esecuzioni oltre 7 giorni, i duplicati passati potrebbero ricomparire.

## Passi futuri
1. Audit della precisione delle categorie e dell'affidabilità delle fonti.
2. Validare ogni nuovo feed RSS, ampliare progressivamente la copertura di tutte le rubriche e attivare soltanto integrazioni social ufficiali/autorizzate.
3. Modulo di stesura originale opzionale, con cap giornaliero rigido e blocco totale su quota esaurita; richiede approvazione dell'utente prima di configurare API.
4. Integrazione a WordPress solo quando il sito ha un endpoint HTTPS raggiungibile, usando Application Password in GitHub Secrets e creazione solo di bozze.
5. Fotografie solo con diritti validi, zero riciclo arbitrario di immagini.

## Correzione qualità (22/11/2026)
- Il primo dossier mostrava notizie estranee a Game & Tech: `MappaMondi` e `aggrappava` contenevano casualmente la sequenza `app`.
- Le parole chiave ora vengono riconosciute come parole complete o radici esplicitamente autorizzate.
- Titoli generici di rubriche TV, ad esempio `TG1 Libri del 22/11/2026`, sono esclusi se non indicano un fatto specifico.
- Test di regressione aggiunti: non scartare una notizia pertinente a causa di una regola troppo generica.
- Il filtro resta preliminare: nessun contenuto diventa automaticamente verificato o pubblicabile.
