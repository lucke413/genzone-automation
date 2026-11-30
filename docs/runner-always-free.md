# Runner GENZONE su Oracle Always Free

## Creare la macchina

Usare un account Free Tier senza upgrade a pagamento. Nella regione principale selezionare esclusivamente risorse marcate Always Free, verificando anche le risorse già allocate nell’account. Configurazione proposta: Ubuntu 24.04 ARM64, VM.Standard.A1.Flex, 1 OCPU, 6 GB di RAM, volume di avvio di 50 GB entro la quota disponibile. Se la forma è esaurita o il riepilogo indica un costo, fermarsi prima della creazione. Per l’accesso SSH usare una chiave personale. Il runner e il gateway richiedono connessioni in uscita; tenere la porta del gateway chiusa in ingresso.

## Preparare Ubuntu

Nella sezione avanzata della nuova istanza, incollare come script cloud-init:

```yaml
#cloud-config
package_update: true
packages:
  - ca-certificates
  - curl
  - docker.io
  - gh
  - git
  - jq
  - python3
  - unzip
runcmd:
  - [systemctl, enable, --now, docker]
  - [usermod, -aG, docker, ubuntu]
```

Dopo la creazione accedere via SSH come ubuntu. Attendere `cloud-init status --wait`. Riconnettersi per applicare l’appartenenza al gruppo docker e verificare `docker info`, `gh --version` e `python3 --version`. Questa macchina è dedicata al repository privato GENZONE.

## Collegare il repository

Aprire https://github.com/lucke413/genzone-automation/settings/actions/runners/new e selezionare Linux / ARM64. Eseguire sulla macchina i comandi di download, verifica e configurazione forniti da GitHub con il token temporaneo mostrato a video. Durante la configurazione aggiungere l’etichetta personalizzata `genzone-free`. Nella cartella del runner eseguire `sudo ./svc.sh install ubuntu` e `sudo ./svc.sh start`. Controllare lo stato con `sudo ./svc.sh status` e verificare che il runner appaia online, libero e con l’etichetta corretta nelle impostazioni GitHub.

Solo allora impostare la variabile Actions del repository `GENZONE_RUNNER` a `genzone-free`. I quattro workflow che leggono la variabile sono redazione, pubblicazione, distribuzione congiunta Facebook/Telegram e watchdog. Le credenziali già presenti nei secret del repository verranno fornite ai rispettivi job. L’istanza FreeLLMAPI viene avviata dalla redazione nel container locale. Conservare il blocco della spesa GitHub per le altre attività che usano ancora runner ospitati.

## Collaudo

Avviare una sola sessione della redazione durante una finestra utile, controllando prima eventuali esecuzioni attive. Verificare assegnazione al runner, avvio Docker, generazione testo e revisione di due immagini via FreeLLMAPI. Il publisher parte dalla coda approvata con controlli sui duplicati. Durante un import manuale controllare prima le bozze con gli stessi slug. Confermare il risultato con ID e URL WordPress pubblici, poi con ricevute Facebook e Telegram. Se GitHub rifiuta anche il job self-hosted prima di assegnarlo, consultare l’avviso sull’account. Non ripeterlo finché il blocco persiste.

La capacità Always Free dipende dalla regione. Oracle può recuperare le istanze gratuite inattive. Nessuna attivazione a pagamento fa parte di questa configurazione.
