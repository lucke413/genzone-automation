# Gen Zone — Legge editoriale

Decisa da Luca il 16 dicembre 2026 e aggiornata lo stesso giorno alle
17:03 con la **riduzione drastica dei controlli**: i controlli che
bloccano la produzione sono ridotti al minimo di verità e diritti.
Queste regole sono permanenti: non vanno revertite né inasprite senza
una nuova decisione esplicita di Luca. Ogni modifica futura al sistema
deve rispettarle e i test devono proteggerle.

## Obiettivo e budget

- Obiettivo: **8 articoli ordinari al giorno** (decisione Luca 22/12/2026: stare nei limiti modelli e minuti Actions gratuiti; sessioni 3+3+2, budget modelli 60 richieste/giorno invariato); gli articoli mancanti
  vanno messi in programmazione entro la sera stessa, continuando a
  testare e riparare finché sono pronti.
- Budget gratuito invariato: **60 richieste al giorno**
  (sessioni Roma 06:00 / 12:00 / 18:00, ripartizione 28+16+16).
  Anche un'eventuale generazione di immagine AI conta come una
  richiesta in questo budget. Nessuna spesa aggiuntiva senza decisione
  esplicita.

## Controlli: solo verità e diritti

Può scartare un articolo soltanto il minimo di verità/diritti:

- fatti supportati dalle fonti recuperate, titolo accurato, niente
  contenuti sensibili (minori, salute privata, accuse non verificate,
  rumor, fonti anonime), niente presentazione fuorviante;
- diritti delle immagini verificati (repertorio con licenza e
  attribuzione, oppure immagine AI originale dichiarata).

Non scartano mai un articolo veritiero: valore editoriale percepito,
stile, originalità formale, "angolo di attualità" giudicato dal
modello, liste di osservazioni del revisore, quote di categoria,
tetti evergreen, orari di rilascio delle riserve, pubblico/taste,
lunghezza o formato oltre i minimi tecnici (titolo ≥15 caratteri,
≥3 blocchi, ≥180 parole), parola chiave SEO oltre il minimo.
Le categorie e i temi guidano solo l'**ordine** del lavoro.
Il verbatim blocca solo la copia sostanziale (≥3 blocchi distinti da
12 parole o una sequenza da 20), non nomi, titoli e citazioni brevi.

## Fonti

- Fonte primaria ufficiale preferita (host first-party/istituzionali
  verificati per categoria; nessun sito di notizie è primario).
- In alternativa **due fonti secondarie indipendenti** concordanti,
  oppure **una sola fonte secondaria reputata** (whitelist verificata,
  fresca ≤72 ore, testo realmente recuperato) con **attribuzione
  esplicita alla testata** nel testo e nessuna conferma indipendente
  dichiarata.
- Mai social o fonti anonime come base dei fatti; mai fatti, link,
  video, prezzi o tag inventati. Data reale della fonte sempre
  rispettata: una notizia vecchia non diventa "di oggi".

## Copertine e immagini

- Copertine **sempre inerenti all'articolo, mai grafica anonima di
  ripiego**.
- Ordine: **immagini di repertorio anche vecchie ma consone** al
  soggetto, con licenza e attribuzione verificate e didascalia che le
  dichiara di repertorio; immagini interne pertinenti allo stesso modo.
- Se non si trova repertorio libero consono, **immagine generata con
  AI inerente al soggetto come ultima ratio**, dichiarata come
  immagine AI (illustrazione, non fotografia dell'evento), senza
  volti di persone reali, loghi o testo. La generazione AI richiede un
  modello immagine gratuito configurato esplicitamente dall'operatore
  (`GENZONE_AI_IMAGE_MODEL` sul gateway esistente); senza quella
  configurazione si usa un'illustrazione editoriale originale inerente
  al soggetto, dichiarata come tale. Mai spacciare un'illustrazione
  per foto dell'evento, mai inventare licenze o approvazioni visive.

## Video e Amazon

- Video TikTok/Instagram (e YouTube) presenti quando il post esatto e
  l'account sono collegati da una pagina first-party o secondaria
  reputata e confermati (oEmbed/evidenza): mai video o account
  inventati.
- Link Amazon affiliati presenti quando un prodotto specifico è
  realmente nominato nell'articolo/fonti, sempre con disclosure
  affiliata e `rel="sponsored"`; mai prezzi, ASIN o tag inventati;
  niente box su temi sensibili.

## Riserve evergreen

- Banca riserve da mantenere a **30**, con priorità nelle sessioni
  entro il budget esistente. Le riserve approvate riempiono qualsiasi
  buco dell'edizione da 8 senza tetti evergreen né orari di rilascio
  che le blocchino. Le riserve già pubblicate non contano come banca.

## Robustezza

- Timeout e letture archivio WordPress non devono uccidere la
  redazione: retry con backoff, fail-closed prima di consumare
  richieste AI.
- Una sessione caduta a zero consumo non brucia il budget: recupero
  solo con prova zero-consumo, mai doppia spesa oltre le 60 richieste.
- Ogni scarto editoriale deve avere un motivo esplicito nel log.

## Allargamento 17 dicembre 2026 (decisione di Luca, ore 11:30)

Luca ha ordinato di allargare ancora le ricerche e diminuire ancora le
restrizioni, perché gli articoli devono uscire subito. Regole vigenti:

- **Notizie prima**: visione foto e ricostruzione riserve usano solo il
  budget avanzato dopo le notizie del giorno; mai sottrarre richieste
  all'edizione di oggi. Budget totale invariato: 60/giorno.
- Ricerche su **tutte le categorie**, più candidati, più fonti
  secondarie reputate italiane; una sola secondaria reputata con
  attribuzione esplicita basta, primaria preferita.
- Freschezza fonti fino a **168 ore** con data reale sempre accurata:
  mai presentare una notizia precedente come annunciata oggi.
- Mix categorie e tetti: solo ordinamento, mai scarto mentre
  l'edizione da 8 è incompleta.
- Formato ampio (120–1200 parole); scarti solo per verità, copia
  sostanziale, tema duplicato già pubblicato o licenza media.
- Dedupe per tema prima di spendere richieste AI: niente riproposte
  di articoli già usciti (es. stesso tour già pubblicato ieri).
- Riserve evergreen utilizzabili dalle 06:00 per riempire i buchi.
- Restano fermi: niente fatti/link/video/prezzi/tag inventati,
  copertine inerenti (repertorio licenziato, illustrazione dichiarata
  ultima ratio, mai grafica anonima), disclosure Amazon, sicurezza
  su minori/suicidio/fonti anonime.
