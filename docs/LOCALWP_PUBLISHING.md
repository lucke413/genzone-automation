# Gen-Zone — test di pubblicazione su LocalWP

**Ambiente esclusivo: LocalWP sul PC.** Nessun collegamento con un sito pubblico è consentito dal bridge. Il repository GitHub non riesce a chiamare direttamente `genzone-test.local`.

## Impostazione
- Modalità editoriale: automatica controllata, massimo **6 articoli pubblicati al giorno** (Europe/Rome).
- L'inserimento WordPress è bloccato finché il controllo del singolo articolo non rileva stato `approved` e tutte le conferme editoriali: fatti, originalità, diritti, titolo, approvazione redazionale.
- Le segnalazioni RSS e gli articoli in `draft` / `in_review` **non** vengono pubblicati.
- Duplicati: confronto slug WordPress (comprese bozze); non si sovrascrivono articoli esistenti.
- Controllo limite: conteggio dei post già pubblicati oggi tramite WordPress, compresi quelli manuali. In caso di errore API non pubblica.
- Sorgenti: inserite come link in fondo al pezzo, senza duplicare il testo delle fonti.
- Foto: non vengono copiate né caricate da siti terzi. I video/reel restano soggetti a verifica e incorporamento consentito.
- **Nessuna approvazione automatica:** il modulo di fact checking / revisione umana è ancora necessario. Non impostare a true le conferme senza aver effettuato la verifica.

## Sul PC Windows
1. Accendere LocalWP e avviare il sito `genzone-test.local`.
2. In WordPress: Utenti → Profilo → Password per le applicazioni (se abilitato) → crearne una dedicata a GENZONE. Se la funzione manca, verificare HTTPS, supporto Application Password e permessi dell'utente; non usare la password di accesso WordPress.
3. Scaricare/aggiornare il repository `lucke413/genzone-automation` sul PC. Usare Python 3.10+.
4. Nella stessa finestra **PowerShell**, impostare le variabili senza scrivere credenziali nei file:
   ```powershell
   $env:WP_URL = "http://genzone-test.local"
   $env:WP_USER = "TUO_UTENTE_WORDPRESS"
   $env:WP_APP_PASSWORD = "PASSWORD_APPLICAZIONE"
   ```
5. Primo test totalmente offline (non legge né modifica WordPress):
   ```powershell
   python -m unittest discover -s tests -v
   python scripts/localwp_publish.py --mode check
   ```
6. Quando ci sono articoli **realmente approvati**, prova di sincronizzazione come bozze:
   ```powershell
   python scripts/localwp_publish.py --mode draft
   ```
   Aprire Bacheca WordPress → Articoli → Bozze e verificare titoli, paragrafi, categoria, fonti e resa grafica.
7. Soltanto dopo revisione del risultato e intenzione di pubblicare sul test locale:
   ```powershell
   python scripts/localwp_publish.py --mode publish --confirm-live
   ```
   **Attenzione:** questo comando può pubblicare gli articoli già approvati; per evitare pubblicazioni premature non utilizzarlo prima del collaudo.

## Limiti e lavoro ancora da fare
Il bridge è un primo componente per test: **non è installato né schedulato nel PC**. Le bozze JSON sono presenti nel repository ma non sono ancora bozze WordPress. Occorre verificare endpoint REST, credenziali, mapping delle categorie e funzionamento effettivo sul PC. La classificazione nelle sottocategorie, la generazione automatica verificata dei testi, l'approvazione editoriale e la schedulazione locale devono essere completate prima di una pubblicazione quotidiana senza intervento. L'approvazione resta necessaria anche in modalità automatica controllata.

Non condividere password applicative in chat, log, commit o screenshot.
