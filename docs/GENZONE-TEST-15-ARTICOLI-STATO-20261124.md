# GENZONE — stato reale del test richiesto: 15 articoli (24 novembre 2026)

## Pubblicato e confermato

**1 articolo su 15 richiesti.** WordPress post ID **61**: [Samurai Jay e Isobel, foto di coppia su Instagram e battuta di Maria ad Amici](https://genzone.altervista.org/samurai-jay-isobel-foto-coppia-battuta-maria-amici-26/).

L'esecuzione reale [GENZONE #45399184403](https://github.com/lucke413/genzone-automation/actions/runs/45399184403) ha confermato:

- WP foto principale #59 e seconda foto #60 effettivamente caricate, crediti **Ferdinando Traversa**, licenze **CC BY-SA 4.0** verificate nell'API Wikimedia Commons.
- Post WordPress #61 stato **publish**, link pubblico restituito da WordPress.
- L'originale post Instagram @samuraijay `https://www.instagram.com/p/DgC3NffiKGN/` è riferito nella scheda editoriale e documentato da R101.

**Difetto del player Instagram individuato e risolto nella versione 1.3.** Il post originale era assente nel markup perché il shortcode non veniva mantenuto nella pagina pubblica; ora il Bridge salva l'URL originale verificato nei postmeta e genera il player nel frontend.

## Correzione applicata e verificata — 24 novembre 2026

- L'utente ha installato il plugin **GENZONE Secure Bridge 1.3**.
- La riparazione firmata HMAC [run #45402137050](https://github.com/lucke413/genzone-automation/actions/runs/45402137050) è riuscita: metadata originale Instagram aggiunto solo all'articolo #61, senza duplicare post o cambiare il testo.
- Il controllo frontend pubblico [run #45401071929, tentativo 2](https://github.com/lucke413/genzone-automation/actions/runs/45401071929) è passato con `data-gz-id="DgC3NffiKGN"` presente nel **vero HTML dell'articolo** insieme allo script Instagram ufficiale, alla fotografia interna e ai crediti.
- Il codice del player e la scheda cliccabile sono verificati nel sorgente pubblico; resta da provare manualmente il clic e il caricamento del contenuto Instagram su browser reale (può dipendere dalle policy della piattaforma e dai consensi).

## Mancano 14 articoli per la richiesta di 15

**14 articoli non pubblicati**, perché non ci sono ancora 14 dossier con verifiche concluse di notizie, testi originali, almeno una foto pertinente con licenza, e media social/TV ufficiali quando richiesti.

- Il catalogo `config/feeds.json` contiene le fonti RSS candidate; `config/source_catalog.json` e `config/social_watchlist.json` contengono ulteriori fonti manuali e social.
- Il dossier `/mnt/data/GENZONE-16-CANDIDATI-MULTIMEDIALI.md` della ricerca del 23/11 elenca 16 segnalazioni con link social, ma **sono candidature non verificate e fotografie og:image senza licenza**. Non è autorizzata la pubblicazione in massa di quelle foto.
- Non trasformare test privati di LocalWP in nuovi scoop, non creare articoli con media generici, non approvare diritti automaticamente e non segnare come collaudato il player senza verifica del post vero.

## Traguardo corretto

Prima verifica completata: il markup del post ufficiale compare nella pagina pubblica e le due fotografie sono presenti. Prossimi passi: test manuale del click-to-load su desktop e smartphone e raccolta/verifica dei 14 ulteriori dossier con media pertinenti e diritti chiari. Pubblicare soltanto articoli che superano tali verifiche; non creare contenuti dimostrativi per raggiungere il numero 15.
