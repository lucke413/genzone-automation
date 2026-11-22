# Roadmap tecnica Gen-Zone

## Stato effettivo
- Repository privato indipendente da AI Vision.
- WordPress in LocalWP: `genzone-test.local`, non raggiungibile da GitHub Actions.
- Tema Gen-Zone v0.9.4 e plugin Stories v1.4 installati e provati dall'utente.
- In GitHub carichiamo solo la **base**: script di controllo e dossier di bozza, nessuna produzione AI automatica.

## Successivamente
1. **Generazione editoriale**: scegliere fonti per le notizie, deduplicare, verificare fatti e licenze.
2. **Stories**: mini-trame di 6 vignette; le immagini vanno consegnate con balloon già disegnati e controllati, senza testo HTML sovrapposto.
3. **Approvazione**: ogni contenuto (testo, illustrazioni e immagini di persone) deve superare la revisione umana; tutela dei minori.
4. **Pubblicazione di prova**: quando WordPress sarà raggiungibile via HTTPS, usare credenziali applicative segrete, solo salvataggio in bozza e verifica di idempotenza per non duplicare articoli.
5. **Pubblicazione programmata**: solo dopo i test WordPress e una separata autorizzazione, con monitoraggio quote API e GitHub.
6. **Sicurezza e privacy**: nessuna chiave nel repository, commenti moderati sul sito, CMP e privacy completate prima del lancio.

## Come verificare
- Azione GitHub `Verifica editoriale Gen-Zone (offline)` su push e PR.
- `Prepara bozza Gen-Zone Stories (manuale)` con pulsante Run workflow.
- Il dossier nell'artefatto non è una pubblicazione WordPress.

## Avvertenza
I messaggi dei personaggi nel JSON sono **solo sceneggiatura**. Il rendering finale del fumetto è un'attività grafica separata che qui non viene eseguita. Questo evita API a pagamento e contenuti duplicati.
