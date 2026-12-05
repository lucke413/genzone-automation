# GENZONE – percorso di correzione dopo rifiuto AdSense, 5 dicembre 2026

Il rifiuto "contenuti di scarso valore" non identifica le singole pagine. Nessuna garanzia di approvazione, numero minimo ufficiale di articoli o parole, né soglia di traffico nota. La politica Google vieta contenuti replicati senza contributo e cita la generazione automatica senza revisione o selezione manuale come esempio inaccettabile.

## Decisioni operative
- Dieci articoli restano un obiettivo massimo ordinario, non una quota da raggiungere con testi riempitivi, repliche o contenuti privi di immagini pertinenti.
- Separare il guasto AI dalla qualità editoriale. Groq indipendente è subordinato a conferma piano gratuito e segreto del proprietario. Non disabilitare controlli, budget o diritti.
- Audit di tutto l'archivio pubblico; confrontare articoli che usano il medesimo annuncio, anche se il testo è diverso. Rivedere BookTok 83/135, PlayStation Plus 75/131, Pinterest Beauty 111/139, Gamerscore 338 se ancora pubblici, e ogni nuova segnalazione. Sono priorità da verificare, non violazioni accertate.
- Rendere riconoscibili le fonti e il contributo originale. Nei reality e nella musica, spiegare decisioni, regole, date, percorsi e conseguenze verificabili; nelle guide, dare esempi e procedure reali, senza fingere test o interviste.
- La selezione editoriale manuale di un campione e la revisione delle pagine a rischio sono necessarie prima di chiedere un riesame. Indicare il vero ruolo dell'automazione e chi cura la pubblicazione, senza inventare autori o competenze.
- Verificare realmente navigazione mobile, pagine informative, contenuti incompleti, strumenti utili, affiliazione e quantità di annunci. Non usare foto, player, sondaggi o parole SEO come sostituto del valore editoriale.
- Consultare Search Console e dati reali di fruizione; non simulare visite, non cambiare date per apparire aggiornati. Non inviare una nuova richiesta finché le modifiche editoriali non siano visibili e verificate sul sito.

Riferimenti ufficiali:
- https://support.google.com/publisherpolicies/answer/11190248?hl=it
- https://support.google.com/adsense/answer/12176698?hl=it
- https://developers.google.com/search/docs/fundamentals/creating-helpful-content

## Attivazione Groq (solo piano gratuito confermato dal proprietario)
Creare una chiave dedicata su https://console.groq.com/keys, verificare piano/limiti nell'account e aggiungerla esclusivamente al secret GitHub `GROQ_API_KEY`. Impostare le repository variables `GENZONE_GROQ_ENABLED=true` e `GENZONE_MULTI_AI_FREE_CONFIRMED=true` solo se il piano gratuito e i limiti sono confermati. Il token Android non cambia. L'adattatore invia solo il testo necessario all'API Groq ufficiale quando Cloudflare ha un blocco di quota o non ha modelli disponibili; richieste entro l'allocazione esistente, limite Groq per sessione e blocco su errori di pagamento/autorizzazione. Test offline non equivalgono a collaudo del conto reale.
