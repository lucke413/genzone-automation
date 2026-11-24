# GENZONE Secure Bridge — collegamento GitHub senza header Authorization

**Stato 24/11/2026**. La REST API pubblica di `https://genzone.altervista.org` funziona. Con una password applicativa correttamente presente nei Secrets GitHub, WordPress restituisce `HTTP 401 / rest_not_logged_in` sia su `/wp-json/wp/v2/users/me` sia via `?rest_route=`. Il test indica che l'autenticazione standard non viene riconosciuta, senza provare quale componente del server ignori l'header.

## Soluzione con firma HMAC

Plugin WordPress `GENZONE Secure Bridge` incluso in `wordpress/genzone-secure-bridge/`, ZIP generato dall'azione GitHub `GENZONE — crea plugin collegamento GitHub sicuro`.

Il plugin è separato dalla Suite GENZONE e dal tema Popzine; **non disinstallarli**.

1. Installare lo ZIP tramite **Plugin → Aggiungi nuovo → Carica plugin**, quindi attivarlo.
2. Aprire **Strumenti → GENZONE — Collegamento GitHub** e premere **Genera chiave per GitHub**.
3. Copiare l'unica chiave a 64 cifre esadecimali mostrata (una sola visualizzazione); non inviarla in chat né inserirla in un file pubblico.
4. Nel repository `lucke413/genzone-automation`, **Settings → Secrets and variables → Actions → New repository secret**, creare il segreto `GENZONE_BRIDGE_SECRET` contenente la chiave.
5. Da GitHub Actions eseguire **GENZONE — test collegamento firmato WordPress**. Il test invia soltanto un `POST` firmato a `/wp-json/genzone-bridge/v1/ping`, e NON crea articoli, immagini, pagine o modifiche.
6. Solo dopo successo verificato: usare **GENZONE — prepara bozza WordPress approvata**, selezionando un dossier già approvato in `editorial/approved/`. Il trasporto può creare **solo una bozza** (mai pubblicare), con titolo e testo originale controllato, verifica editoriale, copertina e fotografia interna reale caricata su WordPress e con diritti dichiarati. Le integrazioni social devono ancora essere testate sul sito prima di usarle come sostituzione della foto interna.

## Sicurezza

- Chiave casuale di 32 byte, rappresentata con 64 caratteri esadecimali; segreto GitHub mascherato.
- Firma HMAC-SHA256 del payload esatto + timestamp + nonce, con finestra di 5 minuti e protezione anti-replay tramite transients.
- Solo richieste sulla destinazione fissa `genzone.altervista.org` e URL HTTPS configurato.
- L'endpoint non accetta HTML arbitrario, non scarica media remoti, verifica la presenza delle immagini nella Media Library locale e non sovrascrive post con slug uguale.
- Nuovo click su **Rigenera e revoca** invalida immediatamente la chiave precedente.
- Non utilizzare chiavi o password principali nei file pubblici. Non installare plugin Basic Auth generici per aggirare il provider.
- Prima della creazione di una bozza reale serve una revisione dei contenuti: **il bridge non dimostra che le licenze e le informazioni di un dossier siano realmente autentiche**; ne applica i flag dichiarati e verifica la presenza dei file.
- La prima verifica HMAC **non è stata eseguita sul WordPress del cliente** finché il plugin non è installato e il segreto non è configurato.

## Riferimenti tecnici

- `scripts/genzone_bridge.py`: firma e test read-only.
- `scripts/altervista_draft.py`: controllo dossier e invio bozza (preferisce il Bridge quando `GENZONE_BRIDGE_SECRET` è disponibile).
- `.github/workflows/check-genzone-secure-bridge.yml`: workflow manuale di prova firmata.
- `.github/workflows/draft-only-altervista.yml`: creazione bozze su avvio manuale e dossier già approvati.
- `.github/workflows/build-genzone-secure-bridge.yml`: lint PHP e test di sicurezza prima della distribuzione.

Nessuno di questi workflow autorizza la pubblicazione pubblica automatica di articoli incompleti.
