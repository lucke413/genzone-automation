# Canale WhatsApp GENZONE

Collegare a Whapi.Cloud il numero amministratore dedicato al magazine. In Whapi verificare nome e link pubblico del canale GENZONE e recuperare il relativo identificativo con GET /newsletters. Nei secret di GitHub Actions impostare WHAPI_TOKEN e WHATSAPP_CHANNEL_ID (identificativo numerico seguito da @newsletter). Conservare il token nei secret.

Avviare il workflow “GENZONE — Canale WhatsApp” in modalità pilot. La prima attivazione considera l’edizione del giorno in Italia e la prova invia al massimo un articolo. Controllare anteprima e link nel canale da un account iscritto. Ripetere pilot per riconciliare la ricevuta dalla cronologia senza inviare un secondo articolo. Dopo il collaudo impostare la variabile WHATSAPP_ENABLED a true. La distribuzione viene controllata ogni tre ore. Il ramo social-whatsapp-state registra ricevute e tentativi. Il job richiede un runner GitHub Actions operativo.

Per ogni invio viene riutilizzato il titolo e l’estratto pubblico di WordPress, senza chiamate ai modelli. Il limite predefinito è 850 richieste Whapi per gli ultimi 31 giorni di calendario italiani. Si può abbassare con WHAPI_REQUEST_LIMIT. Una richiesta viene riservata prima dell’operazione e conta anche in caso di errore. Le operazioni di altri client e del pannello Whapi non entrano in questo contatore. A quota esaurita la coda attende. Un esito ambiguo resta prenotato finché l’URL non compare nella cronologia. Verificare manualmente i casi più vecchi delle ultime 100 voci prima di autorizzare un altro invio.

Il piano gratuito del fornitore è un ambiente di sviluppo. Verificare periodo, contatori e condizioni per il numero prima di autorizzare la produzione. La spesa del provider è separata dalle quote editoriali.
