# Regola Amazon definitiva — integrazione 18/12/2026 (caso Napoli)

Decisione di Luca: un box Amazon che non rimanda a niente di inerente
all'articolo è un errore da correggere anche per il futuro.

1. **Nessun box senza prodotto citato esattamente**: nome contiguo nel
   corpo dell'articolo. Maggioranza di token, citazione solo nel
   titolo o solo in una fonte = nessun box.
2. **Il prodotto deve essere inerente alla notizia**: citato nel
   titolo, citato nelle fonti, oppure opera/prodotto soggetto
   dell'articolo (l'album eseguito al concerto, il cookbook della
   serie protagonista). Un prodotto tangenziale legato solo a una
   persona citata (il libro dell'allenatore in una notizia sul
   ritiro della squadra) non è inerente.
3. **Mai inserire un paragrafo prodotto solo per creare il box.**
   Se la notizia non cita un prodotto inerente, `product=null` e
   nessun box: è l'esito corretto, non un buco da riempire.
4. **Mai box contestuale/generico** derivato da slug, titolo o
   categoria (jeans, sneakers, accessori generici).
5. **Mai sidebar lookbook moda/beauty** su articoli di altre
   categorie (sport, cronaca, cinema...).
6. Query sempre specifica: creatore/brand + nome esatto + categoria.
   Una parola senza creatore = nessun box. Disclosure adiacente,
   `rel="nofollow sponsored noopener noreferrer"`, solo tag
   personalizzato esistente, niente ASIN/prezzi/tag inventati.
   La sidebar generica non conta mai come box dell'articolo.
