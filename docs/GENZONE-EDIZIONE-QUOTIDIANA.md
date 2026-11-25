# Edizione quotidiana GENZONE — orario Europe/Rome

08:00: una sola sessione di ricerca, verifica fonti, testo originale e media ufficiali. L'agente redazionale giornaliero prepara i JSON conformi a scripts/genzone_publish_pilot.py e aggiorna atomicamente editorial/approved/queue.json con edition_date del giorno italiano. La coda può restare parziale o vuota se le verifiche non passano; non inventare flag di controllo o fonti.

09:30–21:30: genzone-publish-now.yml pubblica un solo articolo per fascia, fino a 15 articoli WordPress al giorno. Blocca coda scaduta, slot già occupato e slug già pubblicato. I ritardi di GitHub Actions possono saltare una fascia; non promettere pubblicazione al minuto. Il controllo quota usa date_gmt convertite a Europe/Rome.

Il workflow V16 di scouting resta manuale come diagnostica; non ha più una seconda scansione schedulata. Le straordinarie usano one/single con dossier verificato del giorno e quota residua. Iubenda, suite, tema e social non vengono modificati.

L'avvio della task redazionale non garantisce la riuscita futura di tutte le ricerche o l'accesso al connettore. Verificare il primo report e l'actual run GitHub prima di dichiarare autonomia collaudata.