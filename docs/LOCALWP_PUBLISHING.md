# Gen-Zone — test di pubblicazione su LocalWP

**Ambiente esclusivo: LocalWP sul PC.** Nessun collegamento con un sito pubblico è consentito dal bridge. Il repository GitHub non riesce a chiamare direttamente `genzone-test.local`.

## Impostazione
- Modalità editoriale: automatica controllata, massimo **6 articoli pubblicati al giorno** (Europe/Rome).
- L'inserimento in **Bozze WordPress** accetta testi editoriali strutturalmente validi anche quando devono ancora essere approvati: così è possibile collaudare visivamente il sito. Una bozza **non** è pubblicata.\n- Il comando di pubblicazione è bloccato per ciascun articolo finché lo stato non è `approved` e non sono presenti tutte le conferme editoriali: fatti, originalità, diritti, titolo, approvazione redazionale.
- Le segnalazioni RSS non diventano articoli automaticamente. Gli articoli editoriali `draft` / `in_review` possono essere importati come **bozze private**, ma **non** vengono pubblicati.
- Duplicati: confronto slug WordPress (comprese bozze); non si sovrascrivono articoli esistenti.
- Controllo limite: conteggio dei post già pubblicati oggi tramite WordPress, compresi quelli manuali. In caso di errore API non pubblica.
- Sorgenti: inserite come link in fondo al pezzo, senza duplicare il testo delle fonti.
- Foto: non vengono copiate né caricate da siti terzi. I video/reel restano soggetti a verifica e incorporamento consentito.
- **Nessuna approvazione automatica:** il modulo di fact checking / revisione umana è ancora necessario. Non impostare a true le conferme senza aver effettuato la verifica.

## Python su Windows: tzdata
Python 3.15 e altre installazioni Python su Windows possono non avere i dati dei fusi orari IANA. Se compare `ZoneInfoNotFoundError: No time zone found with key Europe/Rome`, aprire PowerShell e usare lo **stesso interprete** del launcher:
```powershell
py -3 -m pip install tzdata
```
In alternativa, dalla versione aggiornata del file `tools/localwp-test.ps1` il launcher controlla `Europe/Rome` **prima di chiedere le credenziali** e prova a installare `tzdata` solo se manca. Non è necessario riscaricare il repository se il comando PowerShell manuale risolve il problema: ripetere il test dal file CMD già estratto. Nessuna password applicativa va condivisa.

## Sul PC Windows
1. Accendere LocalWP e avviare il sito `genzone-test.local`.
2. In WordPress: Utenti → Profilo → Password per le applicazioni (se abilitato) → crearne una dedicata a GENZONE. Se la funzione manca, verificare HTTPS, supporto Application Password e permessi dell'utente; non usare la password di accesso WordPress.
3. Scaricare/aggiornare il repository `lucke413/genzone-automation` sul PC. Usare Python 3.10+.
4. **Metodo semplificato Windows:** dal repository aggiornato esegui il file `AVVIA-TEST-LOCALWP.cmd` con doppio clic. Il programma chiede indirizzo locale, utente WordPress e password per le applicazioni senza salvarla nel repository. Esegue controllo e sincronizzazione **solo delle bozze**.\n5. **Metodo manuale alternativo:** nella stessa finestra **PowerShell**, impostare le variabili senza scrivere credenziali nei file:
   ```powershell
   $env:WP_URL = "http://genzone-test.local"
   $env:WP_USER = "TUO_UTENTE_WORDPRESS"
   $env:WP_APP_PASSWORD = "PASSWORD_APPLICAZIONE"
   ```
6. Primo test totalmente offline (non legge né modifica WordPress):
   ```powershell
   python -m unittest discover -s tests -v
   python scripts/localwp_publish.py --mode check
   ```
7. Importazione di articoli editoriali **strutturalmente validi**, anche non approvati, come bozze WordPress:
   ```powershell
   python scripts/localwp_publish.py --mode draft
   ```
   Aprire Bacheca WordPress → Articoli → Bozze e verificare titoli, paragrafi, categoria, fonti e resa grafica.
8. Soltanto dopo revisione del risultato e intenzione di pubblicare sul test locale:
   ```powershell
   python scripts/localwp_publish.py --mode publish --confirm-live
   ```
   **Attenzione:** questo comando può pubblicare gli articoli già approvati; per evitare pubblicazioni premature non utilizzarlo prima del collaudo.

## Limiti e lavoro ancora da fare
Il bridge è un primo componente per test: **non è installato né schedulato nel PC**. Le bozze JSON sono presenti nel repository ma non sono ancora bozze WordPress. Occorre verificare endpoint REST, credenziali, mapping delle categorie e funzionamento effettivo sul PC. La classificazione nelle sottocategorie, la generazione automatica verificata dei testi, l'approvazione editoriale e la schedulazione locale devono essere completate prima di una pubblicazione quotidiana senza intervento. L'approvazione resta necessaria anche in modalità automatica controllata.

Non condividere password applicative in chat, log, commit o screenshot.
\n**Importante:** i contenuti importati come bozze non vengono successivamente modificati in automatico dal prototipo; se nel frattempo vengono approvati, il comando `publish` li considera duplicati e li salta. La promozione automatica da bozza a pubblicato è una fase separata, ancora da progettare e verificare. Nessuna approvazione automatica dei contenuti. Il bridge rifiuta host non locali e redirect HTTP.\n
## Correzione REST API 400 — 22/11/2026
Il precedente controllo duplicati usava una stringa di stati `publish,draft,pending,future,private` che alcuni endpoint WordPress rifiutano con HTTP 400. La richiesta è stata sostituita con `status=any&context=edit`, con permessi di lettura delle bozze necessari. Se ora compare **401/403**, controllare utente WordPress, ruolo e Application Password. Il codice visualizza codice e breve messaggio restituito dalla REST API senza mostrare credenziali. La modalità `draft` non conta più i post pubblicati oggi: il limite di 6 vale solo per `publish`. Il rapporto `Published today: 18 of 6` osservato sul sito era il conteggio di post esistenti restituiti da WordPress, non di articoli creati dal test.
Per correggere la copia sul PC, sostituire **solo** `scripts/localwp_publish.py` dalla versione corrente del repository, oppure estrarre una nuova versione completa del repository e avviare `AVVIA-TEST-LOCALWP.cmd` dalla cartella estratta.

## Correzione 400 ripetuto durante la ricerca dei duplicati
Su alcune installazioni WordPress, anche `status=any&context=edit` genera HTTP 400. Il bridge ora effettua un controllo esplicito di autenticazione tramite `GET /wp-json/wp/v2/users/me?context=edit` **prima di qualunque POST**, quindi controlla ogni stato singolarmente (`publish`, `draft`, `pending`, `future`, `private`). In caso di risposta REST non valida, si ferma senza creare contenuti e visualizza codice e breve messaggio restituite da WordPress. Se compare `rest_not_logged_in`, `rest_cannot_view` o un errore analogo, verificare che l'autenticazione con password applicativa sia disponibile e correttamente configurata in LocalWP; un GET pubblico dei post non dimostra che la password sia valida. Nessun workaround che salti la verifica dei duplicati è ammesso.
