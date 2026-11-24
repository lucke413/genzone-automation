# GENZONE — collegamento GitHub al WordPress Altervista (24 novembre 2026)

Sito destinazione: `https://genzone.altervista.org`  
Repository: `lucke413/genzone-automation`

## Risultati verificati

- HTTPS con REST API pubblica **OK** dal runner GitHub (24/11/2026, run `45391013770`).
- GET `/wp-json/` **OK**; WordPress può esporre un discovery JSON oltre i 192 KiB, quindi il test ora legge fino a 8 MiB.
- GET `/wp-json/wp/v2/posts?per_page=1` **OK**.
- Nessuna richiesta di scrittura è stata eseguita.
- Credenziali applicative GitHub **NON configurate**, per cui nessuna lettura privata e nessuna bozza è stata creata.

## Una tantum: autenticazione sicura

1. WordPress → **Utenti → Profilo**. Cercare **Password per le applicazioni** (sui siti dove la funzione è abilitata). Creare una nuova password dal nome `GENZONE GitHub Actions`, conservarla in modo sicuro. **Non utilizzare la password principale WordPress.** Se l'opzione manca, non installare plugin di bypass né inviare credenziali via email/chat: bisogna prima verificare il supporto del provider.
2. GitHub → repository → **Settings → Secrets and variables → Actions → New repository secret**. Creare:
   - `GENZONE_WP_USERNAME`: username WordPress associato alla password applicativa;
   - `GENZONE_WP_APP_PASSWORD`: password per le applicazioni appena generata.
   I segreti non devono essere scritti nei file del repository, nelle Issue o in chat.
3. GitHub → **Actions → GENZONE — controlla collegamento WordPress Altervista → Run workflow**. Il test verifica in sola lettura `/wp-json/wp/v2/users/me?context=edit` e la capacità di modificare articoli. Non crea né modifica nulla.
4. Solo dopo un test autenticato OK, usare **GENZONE — prepara bozza WordPress approvata**. Occorre un dossier JSON originale sotto `editorial/approved/`, con fonti primarie, verifica redazionale, fotografia di copertina e una seconda foto con licenze, ID WordPress reali e crediti verificati.
5. Eseguire prima `mode=check`; eventualmente `mode=create-draft` crea una **bozza privata**, mai un post pubblico. Lo script blocca duplicati per slug, documenti privi di controlli e media che non risultano immagini caricate sul WordPress esatto.

## Stato delle automazioni

`genzone-v16-newsroom.yml`: scouting e dossier, **non pubblicazione**.  
`check-altervista-connection.yml`: sola lettura; può usare credenziali se presenti.  
`draft-only-altervista.yml`: solo su avvio manuale esplicito, solo per dossier già revisionati e con almeno due fotografie autorizzate, soltanto stato `draft`.  
**La pubblicazione automatica pubblica di 15 articoli completi non è ancora attivata.**

### Perché non scrivere subito 15 notizie

La disponibilità di link social e `og:image` non prova l'autorizzazione fotografica né la riproducibilità del player. Non vanno usati i 15 vecchi post dimostrativi come prova tecnica di un flusso editoriale corretto. La funzione che incorpora autonomamente social video deve essere prima testata specificamente su Altervista.

## Troubleshooting

- `HTTP 401/403`: password per applicazioni, ruolo WordPress, regole firewall o autenticazione disabilitata. Non inserire credenziali nei log pubblici.
- `HTTP 301` verso HTTP: verificare impostazioni HTTPS WordPress; il client **rifiuta** redirect contenenti credenziali.
- `Non-JSON response`: verificare blocchi del provider, plugin cache e permalink. Non interpretare una semplice risposta grande troncata come errore REST.
- `Password per le applicazioni` mancante nel profilo: verificare prima la disponibilità con il provider; non sostituire con la password principale.
- `slug already exists`: il sistema rifiuta sovrascritture e richieste duplicate, per proteggere l'archivio.

## Nota sull'hosting futuro Aruba

Gli URL e il dominio sono attualmente bloccati su `genzone.altervista.org` per prevenire la fuga di credenziali. Prima di migrare ad Aruba saranno aggiornati esclusivamente dopo aver confermato il dominio definitivo e HTTPS.
