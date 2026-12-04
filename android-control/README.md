# GENZONE Control 1.0
App Android nativa, senza servizi in background, senza pubblicità, senza SDK di analytics.
- Android 8.0+ (API 26), target Android 15 (API 35), indipendente dall'architettura CPU.
- Logo, wordmark e colori originali del tema popzine.
- Dati pubblici WordPress e snapshot dell'inventario ordinario dai log di GitHub Actions, con orario.
- Il pulsante di emergenza invoca il workflow genzone-recover-now.yml sul branch main. Gli altri pulsanti invocano esclusivamente i workflow di copertine, social e verifica riserve.
- Nessun token o segreto nel pacchetto: impostare un fine-grained personal access token limitato a lucke413/genzone-automation, Actions read/write. Il token viene cifrato tramite Android Keystore (AES/GCM) e non viene inviato a WordPress.
- L'accettazione di un comando non equivale a una pubblicazione; controllare il registro. Il contatore pubblico include eventuali straordinari; la quota ordinaria è quella dell'ultimo audit verificato. Il comando non aumenta la quota AI.
- Compilare con bash android-control/build.sh in un ambiente con Android SDK 35, JDK e Python/Pillow. La build Actions verifica firma e integrità del pacchetto.
- Se non è configurato un keystore persistente del proprietario, la prima APK è firmata con una chiave di test generata dal runner. I successivi aggiornamenti richiederanno una chiave persistente o disinstallazione/reinstallazione. Non distribuire mai la chiave privata.
