# Questionario Likert – Streamlit + Supabase

Una scelta obbligatoria dell’artefatto (A, B, C) seguita da due domande obbligatorie su scala 1–5. Ogni invio crea una riga nel database con data e ora. Non vengono richiesti nomi o email.

1. Crea un progetto su https://supabase.com/dashboard. Nel SQL Editor esegui `database.sql` se la tabella non esiste ancora. Se hai già creato la tabella `risposte` della versione precedente, esegui invece `aggiornamento_database.sql` prima di aggiornare app.py su GitHub. Le risposte precedenti resteranno nel database con artefatto NULL.
2. Copia il Project URL (dal pannello Connect o dalle impostazioni Data API) e la Secret key `sb_secret_...` da Settings → API Keys. Non pubblicare la chiave.
3. Carica `app.py` e `requirements.txt` nella radice di un repository GitHub. Se hai già pubblicato l’app, sostituisci soltanto `app.py` nel repository esistente; i Secrets e le dipendenze restano invariati. Gli altri file sono di supporto. Non caricare credenziali reali su GitHub.
4. Su https://share.streamlit.io crea una app, scegli repository, branch e `app.py`. Nelle Advanced settings → Secrets incolla il contenuto di `secrets.example.toml`, sostituendo entrambi i valori con quelli reali. Esegui Deploy.
5. Apri il link Streamlit, rispondi e invia. Controlla la riga in Supabase → Table Editor → risposte. Da Supabase puoi esportare il CSV.

Per esecuzione locale: `pip install -r requirements.txt`, crea `.streamlit/secrets.toml` con le credenziali reali, poi `streamlit run app.py`.

Scala: 1 per niente d'accordo, 2 poco d'accordo, 3 né d'accordo né in disaccordo, 4 abbastanza d'accordo, 5 completamente d'accordo.

Il server usa una chiave segreta privilegiata, mantenuta nei Secrets di Streamlit. I ruoli pubblici non possono leggere o scrivere direttamente nella tabella. Non è prevista autenticazione dei partecipanti: una nuova sessione può inviare altre risposte. Non usare dati reali dell'ente prima di verificare le policy applicabili.
