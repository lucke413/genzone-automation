# Gen Zone — Legge editoriale

Decisa da Luca il 16 dicembre 2026. Queste regole sono permanenti:
non vanno revertite né allentate oltre senza una nuova decisione
esplicita di Luca. Ogni modifica futura al sistema deve rispettarle
e i test devono proteggerle.

## Obiettivo e budget

- Obiettivo: **15 articoli ordinari al giorno**.
- Budget gratuito invariato: **60 richieste al giorno**
  (sessioni Roma 06:00 / 12:00 / 18:00, ripartizione 28+16+16).
- Nessuna spesa aggiuntiva senza decisione esplicita.

## Fonti

- Fonti ufficiali allargate per categoria: host first-party e
  istituzionali verificati uno a uno. Nessun sito di notizie è
  promosso a fonte primaria.
- Fonti secondarie ammesse **solo con doppia corroborazione
  indipendente**: due host diversi, entrambe fresche (≤72 ore),
  stessi fatti chiave, attribuzione esplicita a entrambe.
  Mai social, mai fonti anonime, mai testi fotocopia (wire-copy).
  Una sola fonte secondaria viene bloccata prima di scrivere.

## Immagini

- Prima le **immagini di repertorio anche vecchie ma consone**
  al soggetto, con licenza e attribuzione verificate e pertinenza
  mantenuta. Nessuna foto generica fuorviante spacciata per evento.
- La **grafica editoriale approvata è solo ultima risorsa, al
  minimo**: si usa soltanto quando non esiste nessuna immagine
  di repertorio o attuale consona e licenziata, con motivo
  registrato nel log (`GRAPHIC LAST RESORT`).

## Riserve evergreen

- Banca riserve da **ricostruire e mantenere a 30**, con priorità
  in ogni sessione editoriale entro il budget esistente.
- Le riserve già pubblicate non contano come banca disponibile.

## Robustezza

- Timeout e letture archivio WordPress non devono uccidere la
  redazione: retry con backoff, fail-closed prima di consumare
  richieste AI.
- Una sessione caduta a zero consumo non brucia il budget:
  recupero della stessa sessione solo con prova zero-consumo,
  mai doppia spesa oltre le 60 richieste giornaliere.
- Ogni scarto editoriale deve avere un motivo esplicito nel log.
