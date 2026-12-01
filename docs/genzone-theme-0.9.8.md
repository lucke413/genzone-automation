# GENZONE — tema 0.9.8 e Suite 18.10.15

Aggiornamento del 1 dicembre 2026 richiesto dal proprietario per eliminare il riquadro community del tema.

Il tema Popzine è ora versionato in `wordpress/themes/popzine/`. La base è il pacchetto originale Altervista 0.9.7 del 24 novembre. Versione e cinque asset pubblici sono stati confrontati con il sito: coincidono byte per byte. Il PHP installato richiede una verifica tramite WordPress prima di sostituire l'intero tema, per conservare eventuali modifiche successive effettuate sul server.

## Modifiche

- Rimossi il renderer del riquadro e le due chiamate nel template degli articoli, all'inizio e alla fine.
- Rimossi i relativi stili. Il riquadro non viene più generato per lettori o amministratori, con o senza canali configurati.
- Incrementata la versione del tema a 0.9.8, usata anche per la versione degli asset.
- Rimosso dalla Suite il precedente tentativo di cancellazione JavaScript e aggiornato il pacchetto a 18.10.15.
- Conservati i pulsanti di condivisione, la barra social, i widget della Suite, i sondaggi e il contenuto degli articoli.

## Pacchetti e installazione

`python3 scripts/build_genzone_theme.py` genera `build/genzone-theme-v0.9.8.zip`, con radice `popzine/`. Lo stesso pacchetto viene prodotto dal workflow **GENZONE — pacchetto tema**. È un tema, da installare in **Aspetto → Temi → Aggiungi nuovo → Carica tema**, sostituendo il tema già installato con lo stesso identificativo.

Aggiornare prima il tema e poi la Suite. La Suite dispone del proprio workflow e ZIP separato, da installare nella sezione Plugin. L'aggiornamento della sola Suite non rimuove il renderer PHP del tema precedente e toglie il vecchio filtro JavaScript.

Il commit e gli artifact GitHub non installano file su Altervista. I workflow editoriali e il Secure Bridge gestiscono articoli e media, senza aggiornare temi o plugin. L'applicazione sul sito richiede una sessione amministrativa WordPress; non avviare pubblicazioni per applicare questa modifica.

## Verifica

Prima dell'installazione: sintassi PHP, integrità dello ZIP e confronto del tema con la base. Dopo l'installazione: controllare un articolo sia come amministratore sia come visitatore e verificare la versione 0.9.8. Non occorre riscrivere gli articoli: il riquadro proveniva dal template e non dai contenuti dei 70 articoli pubblicati verificati.
