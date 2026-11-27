# GENZONE – Telegram

1. Creare un canale pubblico Gen-Zone (username disponibile a scelta).
2. Creare un bot con @BotFather e /newbot. Non pubblicare il token in chat, in file o nei log.
3. Aggiungere il bot come amministratore del canale con il solo permesso di pubblicare messaggi.
4. In Settings > Secrets and variables > Actions, creare i repository secrets TELEGRAM_BOT_TOKEN e TELEGRAM_CHAT_ID (valore @username del canale oppure ID numerico -100...).
5. Eseguire GENZONE — Telegram automatico in modalità check; verifica identità e permessi senza inviare messaggi.
6. Dopo controllo del canale, creare la repository variable TELEGRAM_ENABLED con valore true. Eseguire publish una prima volta per inizializzare il registro. Solo i post pubblicati da quel momento saranno condivisi (finestra di recupero 24 ore). Non reinvia l'archivio. In caso di timeout o risposta ambigua, verificare manualmente il canale e il registro prima di ogni nuovo invio.
7. WordPress > GENZONE Profili social: impostare il link pubblico https://t.me/USERNAME.

Il messaggio comprende copertina verificata, titolo, estratto, link con UTM Telegram e credito della foto. I voti e gli altri canali non sono modificati. I segreti restano in GitHub Actions; nessun token viene scritto nel registro. Disattivare TELEGRAM_ENABLED per fermare gli invii.
