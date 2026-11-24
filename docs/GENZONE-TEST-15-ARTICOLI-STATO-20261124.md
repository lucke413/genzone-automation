# GENZONE — stato reale del test richiesto: 15 articoli (24 novembre 2026)

## Pubblicato e confermato

**1 articolo su 15 richiesti.** WordPress post ID **61**: [Samurai Jay e Isobel, foto di coppia su Instagram e battuta di Maria ad Amici](https://genzone.altervista.org/samurai-jay-isobel-foto-coppia-battuta-maria-amici-26/).

L'esecuzione reale [GENZONE #45399184403](https://github.com/lucke413/genzone-automation/actions/runs/45399184403) ha confermato:

- WP foto principale #59 e seconda foto #60 effettivamente caricate, crediti **Ferdinando Traversa**, licenze **CC BY-SA 4.0** verificate nell'API Wikimedia Commons.
- Post WordPress #61 stato **publish**, link pubblico restituito da WordPress.
- L'originale post Instagram @samuraijay `https://www.instagram.com/p/DgC3NffiKGN/` è riferito nella scheda editoriale e documentato da R101.

**Problema riscontrato nel collaudo frontend:** la versione 1.2 installata ha pubblicato testo e foto, ma la scheda social non è stata visualizzata. Verifica tramite GitHub Actions: lo stylesheet del player è presente, ma il token `data-gz-id="DgC3NffiKGN"` è assente. Non confondere la presenza del CSS con la presenza del player. Nessun collaudo del click può essere considerato superato finché l'ID originale non compare nella pagina.

## Correzione preparata (Bridge 1.3)

Il plugin GENZONE Secure Bridge 1.3 salva l'elenco social verificato nei postmeta del singolo articolo, e rende dinamicamente la scheda ufficiale nel corpo dell'articolo. Il nuovo endpoint HMAC **`repair-social`** permette di aggiungere all'articolo #61 solo il post originale già verificato, senza riscrivere testo, media, titolo, permalink o data. È stato predisposto il workflow `GENZONE — ripara post Instagram ufficiale nel primo articolo`, che deve essere attivato **solo dopo che l'utente ha installato la v1.3**. È ancora da eseguire: non affermare che Instagram sia visibile prima del test positivo.

## Mancano 14 articoli per la richiesta di 15

**14 articoli non pubblicati**, perché non ci sono ancora 14 dossier con verifiche concluse di notizie, testi originali, almeno una foto pertinente con licenza, e media social/TV ufficiali quando richiesti.

- Il catalogo `config/feeds.json` contiene le fonti RSS candidate; `config/source_catalog.json` e `config/social_watchlist.json` contengono ulteriori fonti manuali e social.
- Il dossier `/mnt/data/GENZONE-16-CANDIDATI-MULTIMEDIALI.md` della ricerca del 23/11 elenca 16 segnalazioni con link social, ma **sono candidature non verificate e fotografie og:image senza licenza**. Non è autorizzata la pubblicazione in massa di quelle foto.
- Non trasformare test privati di LocalWP in nuovi scoop, non creare articoli con media generici, non approvare diritti automaticamente e non segnare come collaudato il player senza verifica del post vero.

## Traguardo corretto

Aggiornare il Bridge alla v1.3; attivare `repair-social` per l'articolo #61 con firma GitHub; eseguire `scripts/check_genzone_live_pilot.py` per verificare *la vera scheda con l'ID Instagram originale nell'HTML pubblico* e le due foto. Solo allora utilizzare lo stesso processo per altri articoli che superano i controlli, con massimo **15 pubblicazioni reali**, non mock.
