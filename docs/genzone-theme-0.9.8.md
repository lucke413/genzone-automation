# GENZONE — tema 0.9.8 e Suite 18.10.16

Aggiornamento del 1 dicembre 2026 richiesto dal proprietario per eliminare il riquadro community del tema.

La Suite 18.10.16 aggiunge una rimozione lato server delle sezioni con classe esatta `pz-follow-widget`. Funziona anche quando Altervista continua a eseguire il tema 0.9.7 e quando un vecchio MU-plugin fornisce già `gz18_assets`. Il modulo viene caricato direttamente dalla Suite, indipendentemente dai moduli grafici precedenti.

Il tema Popzine è ora versionato in `wordpress/themes/popzine/`. La base è il pacchetto originale Altervista 0.9.7 del 24 novembre. Versione e cinque asset pubblici sono stati confrontati con il sito: coincidono byte per byte. Il PHP installato richiede una verifica tramite WordPress prima di sostituire l'intero tema, per conservare eventuali modifiche successive effettuate sul server.

## Modifiche

- Rimossi il renderer del riquadro e le due chiamate nel template degli articoli, all'inizio e alla fine.
- Rimossi i relativi stili. Il riquadro non viene più generato per lettori o amministratori, con o senza canali configurati.
- Incrementata la versione del tema a 0.9.8, usata anche per la versione degli asset.
- Nella Suite 18.10.15 era stato rimosso il precedente tentativo di cancellazione JavaScript. La 18.10.16 elimina il riquadro dall’HTML restituito al browser, anche nell’anteprima amministratore del tema precedente.
- Conservati i pulsanti di condivisione, la barra social, i widget della Suite, i sondaggi e il contenuto degli articoli.

## Pacchetti e installazione

`python3 scripts/build_genzone_theme.py` genera `build/genzone-theme-v0.9.8.zip`, con radice `popzine/`. Lo stesso pacchetto viene prodotto dal workflow **GENZONE — pacchetto tema**. È un tema, da installare in **Aspetto → Temi → Aggiungi nuovo → Carica tema**, sostituendo il tema già installato con lo stesso identificativo.

Per rimuovere il riquadro sul sito attuale è sufficiente aggiornare **GENZONE Suite Altervista alla 18.10.16** dalla sezione Plugin, sostituendo la versione precedente. Il modulo non richiede un ulteriore aggiornamento del tema. Il tema 0.9.8 resta disponibile come sorgente ripulito per le installazioni future.

La rimozione corrisponde al token di classe `pz-follow-widget`, non a una ricerca generica della parola social. Il modulo mantiene il markup esterno e salta script, stili e commenti. I riquadri con classe `gz18-follow-widget`, i pulsanti di condivisione e le altre sezioni restano separati. In caso di markup incompleto il filtro conserva l’HTML originale.

Il commit e gli artifact GitHub non installano file su Altervista. I workflow editoriali e il Secure Bridge gestiscono articoli e media, senza aggiornare temi o plugin. L'applicazione sul sito richiede una sessione amministrativa WordPress; non avviare pubblicazioni per applicare questa modifica.

## Verifica

Prima dell’installazione: sintassi PHP, integrità dello ZIP e test `tests/wp_retired_community_smoke.php` sul markup del riquadro, le due posizioni, le sezioni annidate e la conservazione di script, media e altri widget. Dopo l’installazione: verificare Suite 18.10.16, il caricamento del modulo nell’HTML pubblico e l’assenza del riquadro su un articolo aperto come amministratore. Il commit e i test locali non certificano l’avvenuta installazione.

Non occorre riscrivere gli articoli: il riquadro proveniva dal template e non dai contenuti dei 70 articoli pubblicati verificati.
