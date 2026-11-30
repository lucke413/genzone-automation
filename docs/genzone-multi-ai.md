# Redazione automatica GENZONE

Il workflow editoriale avvia FreeLLMAPI sul runner, con un container temporaneo raggiungibile solo dal job. Generazione delle bozze, revisione del testo e delle due foto e produzione delle riserve usano il client del gateway. Se manca il gateway, il client interrompe la richiesta. Il workflow conserva il nome storico per compatibilità con publisher e watchdog.

Il container registra Cloudflare Workers AI usando i secret CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN. Per il testo richiede @cf/openai/gpt-oss-120b e per le foto @cf/meta/llama-4-scout-17b-16e-instruct. Può registrare anche Groq quando la relativa abilitazione e la conferma del piano gratuito sono attive. Il job non importa chiavi Google né impostazioni dall’app desktop. La ricerca delle fonti e la consegna a WordPress e ai social restano operazioni distinte dall’inferenza.

La prenotazione giornaliera limita le richieste editoriali al gateway. I limiti dei fornitori e la disponibilità del runner si verificano separatamente. Il collaudo online richiede una bozza e una revisione con due immagini riuscite, ID WordPress pubblici e ricevute Facebook e Telegram.
