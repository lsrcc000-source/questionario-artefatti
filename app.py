"""Questionari del laboratorio e dashboard live riservata al ricercatore."""
import hmac
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from supabase import create_client

PRODOTTI = {'UTENTI': ['A', 'A1', 'B', 'C'], 'COMUNICATORI': ['A', 'B', 'C']}
TABELLE = {'UTENTI': 'risposte_utenti', 'COMUNICATORI': 'risposte_comunicatori'}
ACCORDO = ['Per niente d’accordo', 'Poco d’accordo', 'Né d’accordo né in disaccordo',
           'Abbastanza d’accordo', 'Molto d’accordo']
DIFFICOLTA = ['Per niente difficile', 'Poco difficile', 'Moderatamente difficile',
              'Abbastanza difficile', 'Molto difficile']
INFLUENZA = ['Per niente', 'Poco', 'Moderatamente', 'Abbastanza', 'Molto']
UTENTI = {
    'q1': 'Il messaggio è chiaramente riconoscibile.',
    'q2': 'Il ruolo di chi parla emerge chiaramente.',
    'q3': 'Il formato scelto è adatto a comunicare il messaggio.',
    'q4': 'Gli elementi del prodotto (titolo, colori, musica, ecc.) sono efficaci per esprimere il messaggio.',
    'q5': 'I dati geospaziali supportano adeguatamente la comunicazione del messaggio.',
}
ASPETTI = {
    'ruolo': 'Interpretare il ruolo assegnato',
    'messaggio': 'Definire il messaggio principale',
    'scelta_dati': 'Scegliere quali dati utilizzare',
    'interpretazione_dati': 'Interpretare i dati e i loro limiti',
    'formato': 'Scegliere il formato',
    'sequenza': 'Organizzare il contenuto in una sequenza',
    'gruppo': 'Lavorare e prendere decisioni nel gruppo',
}
DIFF = {f'd_{k}': v for k, v in ASPETTI.items()}
INFL = {f'i_{k}': v for k, v in ASPETTI.items() if k not in ('ruolo', 'gruppo')}
COMUNI = ['id', 'created_at', 'submission_id', 'prodotto']
COLONNE = {
    'UTENTI': COMUNI + ['q1', 'q2', 'q3', 'q4', 'q4a', 'q4b', 'q5', 'omissione', 'omissione_testo', 'consegna_percepita'],
    'COMUNICATORI': COMUNI + list(DIFF) + list(INFL) + ['omissione', 'omissione_testo', 'scelte_individuali'],
}
CONSEGNA = '7. Secondo te, quale compito era stato assegnato al gruppo che ha realizzato il prodotto?'
SCELTE = '4. Se avessi lavorato individualmente, avrei fatto le stesse scelte del gruppo.'
TESTI_APERTI = ('q4a', 'q4b', 'consegna_percepita', 'omissione_testo')
COLORI_ACCORDO = ['#AD454A', '#E4A5A1', '#BFC5CB', '#91C6B3', '#247B65']
COLORI_DIFFICOLTA = ['#D6EAF8', '#A9CCE3', '#5499C7', '#2874A6', '#154360']
COLORI_INFLUENZA = ['#E8E2F3', '#C9B8E5', '#A48ACB', '#7956A8', '#51327B']


def client():
    # Non esporre credenziali al browser o nei messaggi di errore.
    return create_client(st.secrets['SUPABASE_URL'], st.secrets['SUPABASE_KEY'])


def scegli(tipo):
    st.session_state['tipo_questionario'] = tipo
    st.session_state['submission_id'] = str(uuid4())
    st.session_state.pop('inviato', None)
    st.session_state.pop('pending', None)


def home():
    for key in ('tipo_questionario', 'submission_id', 'inviato', 'pending'):
        st.session_state.pop(key, None)


def pulsanti_percorso(callback, attivo=None, prefisso=''):
    cols = st.columns(2)
    for col, tipo in zip(cols, TABELLE):
        col.button(tipo, key=f'{prefisso}_{tipo}', type='primary' if tipo == attivo else 'secondary',
                   use_container_width=True, on_click=callback, args=(tipo,))
        if prefisso == 'partecipante':
            col.caption('Chi legge il contenuto' if tipo == 'UTENTI' else 'Chi ha prodotto il contenuto')


def legenda(labels, na=False):
    testo = ' · '.join(f'{i} = {v}' for i, v in enumerate(labels, 1))
    st.caption(testo + (' · Non applicabile = fuori scala' if na else ''))


def scala(testo, key, na=False):
    return st.radio(testo, [1, 2, 3, 4, 5, 0] if na else [1, 2, 3, 4, 5],
                    format_func=lambda x: 'Non applicabile' if x == 0 else str(x),
                    horizontal=True, index=None, key=key)


def domanda_omissione(testo, dettaglio, prefix):
    scelta = st.radio(testo, ['Sì', 'No'], index=None, horizontal=True, key=prefix+'om')
    nota = st.text_area(dettaglio, max_chars=2000, key=prefix+'om_testo', height=90,
                        help='Compila soltanto se hai risposto Sì. Non inserire nomi o dati personali.')
    return (None if scelta is None else scelta == 'Sì'), nota.strip()


def form_utenti(prefix):
    st.write('Valuta il prodotto che stai osservando.')
    prodotto = st.radio("Sto guardando il prodotto:", PRODOTTI['UTENTI'], index=None,
                         horizontal=True, key=prefix+'prodotto')
    st.divider()
    st.markdown('**Indica il tuo grado di accordo con le seguenti affermazioni.**')
    legenda(ACCORDO)
    dati = {'prodotto': prodotto}
    for i, (k, testo) in enumerate(UTENTI.items(), 1):
        dati[k] = scala(f'{i}. {testo}', prefix+k)
        if k == 'q4':
            dati['q4a'] = st.text_area('4.a Quali elementi sono risultati più efficaci?', max_chars=2000, key=prefix+'q4a').strip()
            dati['q4b'] = st.text_area('4.b Quali elementi sono risultati meno efficaci?', max_chars=2000, key=prefix+'q4b').strip()
    st.divider()
    dati['omissione'], dati['omissione_testo'] = domanda_omissione(
        '6. Nel prodotto presentato, è stato lasciato fuori qualche aspetto?', '6.a Se sì, quale? Perché?', prefix)
    st.divider()
    dati['consegna_percepita'] = st.text_area(CONSEGNA, max_chars=2000, key=prefix+'consegna', help='Descrivi con parole tue quale pensi fosse la consegna iniziale. Se non riesci a individuarla, scrivilo.').strip()
    return dati


def form_comunicatori(prefix):
    st.write('Rifletti sul processo di realizzazione del prodotto del tuo gruppo.')
    dati = {'prodotto': st.radio("Il mio gruppo ha realizzato il prodotto:", PRODOTTI['COMUNICATORI'], index=None,
                                  horizontal=True, key=prefix+'prodotto')}
    st.divider()
    st.subheader('1. Quanto è stato difficile affrontare ciascuno di questi aspetti?')
    legenda(DIFFICOLTA)
    for k, testo in DIFF.items():
        dati[k] = scala(testo, prefix+k)
    st.divider()
    st.subheader('2. Quanto il ruolo assegnato al tuo gruppo ti ha condizionato nelle varie scelte?')
    legenda(INFLUENZA)
    for k, testo in INFL.items():
        dati[k] = scala(testo, prefix+k)
    st.divider()
    dati['omissione'], dati['omissione_testo'] = domanda_omissione(
        '3. Nel costruire il prodotto, è stato lasciato fuori qualche aspetto?', '3.a Se sì, quale? Perché?', prefix)
    st.divider()
    legenda(ACCORDO, na=True)
    dati['scelte_individuali'] = scala(SCELTE, prefix+'scelte_individuali', na=True)
    return dati


def valida(tipo, dati):
    if dati.get('prodotto') not in PRODOTTI[tipo]:
        return 'Seleziona un prodotto: ' + ', '.join(PRODOTTI[tipo]) + '.'
    campi = UTENTI if tipo == 'UTENTI' else {**DIFF, **INFL}
    for k, testo in campi.items():
        opzioni = range(1, 6)
        if type(dati.get(k)) is not int or dati[k] not in opzioni:
            return f'Completa la risposta: {testo}'
    if tipo == 'UTENTI':
        for k, label in [('q4a', '4.a'), ('q4b', '4.b'), ('consegna_percepita', '7')]:
            if not dati.get(k, '').strip():
                return f'Completa la risposta aperta {label}. Se non sai rispondere, puoi indicarlo.'
    elif type(dati.get('scelte_individuali')) is not int or dati['scelte_individuali'] not in range(6):
        return 'Completa la domanda 4 sulle scelte individuali.'
    if type(dati.get('omissione')) is not bool:
        return 'Rispondi Sì o No alla domanda sugli aspetti lasciati fuori.'
    if dati['omissione'] and not dati.get('omissione_testo', '').strip():
        return 'Specifica quale aspetto è stato lasciato fuori e perché.'
    return None


def salva(db, tipo, payload):
    # Un UUID per invio: un retry dopo un problema di rete non duplica la riga.
    tabella = db.table(TABELLE[tipo])
    tabella.upsert(payload, on_conflict='submission_id', ignore_duplicates=True).execute()
    verifica = (db.table(TABELLE[tipo]).select('submission_id')
                .eq('submission_id', payload['submission_id']).limit(1).execute().data)
    if not verifica or verifica[0]['submission_id'] != payload['submission_id']:
        raise RuntimeError('Invio non verificato')


def tenta_invio(tipo):
    try:
        salva(client(), tipo, st.session_state['pending'])
    except Exception:
        st.error('Salvataggio non confermato. Riprova senza chiudere questa pagina: lo stesso invio non verrà duplicato.')
    else:
        st.session_state.pop('pending', None)
        st.session_state['inviato'] = True
        st.rerun()


def questionario():
    st.title('Questionario del laboratorio')
    tipo = st.session_state.get('tipo_questionario')
    if not tipo:
        st.write('Seleziona il tuo ruolo nell’attività.')
        pulsanti_percorso(scegli, prefisso='partecipante')
        return
    st.subheader(tipo)
    if st.session_state.get('inviato'):
        st.success('Risposte registrate. Grazie per la partecipazione.')
        st.button('Torna alla scelta dei questionari', on_click=home)
        return
    if st.session_state.get('pending') is not None:
        st.warning('È presente un invio da confermare. Riprova prima di compilare un altro questionario.')
        if st.button('Riprova salvataggio', type='primary'):
            tenta_invio(tipo)
        return
    st.button('← Torna alla scelta', on_click=home)
    st.caption('Tutte le risposte sono obbligatorie, salvo la spiegazione quando rispondi No. Non inserire dati personali.')
    prefix = st.session_state['submission_id'] + '_'
    with st.form('questionario_'+prefix):
        dati = form_utenti(prefix) if tipo == 'UTENTI' else form_comunicatori(prefix)
        invia = st.form_submit_button('Invia risposte', type='primary', use_container_width=True)
    if invia:
        errore = valida(tipo, dati)
        if errore:
            st.warning(errore)
            return
        if not dati['omissione']:
            dati['omissione_testo'] = None
        st.session_state['pending'] = {'submission_id': st.session_state['submission_id'], **dati}
        tenta_invio(tipo)
        # Se il salvataggio fallisce, mostra la schermata di retry senza il form.
        st.rerun()


def leggi_risposte(db, tipo):
    # Snapshot fino all'ultimo ID osservato: paginazione oltre il limite API.
    tabella, colonne = TABELLE[tipo], COLONNE[tipo]
    ultimo = db.table(tabella).select('id').order('id', desc=True).limit(1).execute().data
    if not ultimo:
        return pd.DataFrame(columns=colonne)
    massimo, cursore, righe = ultimo[0]['id'], 0, []
    while True:
        pagina = (db.table(tabella).select(','.join(colonne)).gt('id', cursore)
                  .lte('id', massimo).order('id').limit(500).execute().data)
        if not pagina:
            break
        righe.extend(pagina)
        cursore = pagina[-1]['id']
        if cursore >= massimo:
            break
    return pd.DataFrame(righe, columns=colonne)


def distribuzione(valori, na=False):
    s = pd.Series(valori)
    counts = [int(s.eq(x).sum()) for x in range(1, 6)]
    non_app = int(s.eq(0).sum()) if na else 0
    n = sum(counts)
    p = [100*c/n if n else 0.0 for c in counts]
    return n, counts, p, non_app


def righe_distribuzione(df, domande, prodotti, na=False):
    righe = []
    for k, domanda in domande.items():
        for a in prodotti:
            n, counts, p, non_app = distribuzione(df.loc[df['prodotto'].eq(a), k], na)
            righe.append({'domanda': domanda, 'prodotto': a, 'n': n, 'counts': counts,
                          'p': p, 'na': non_app})
    return righe


def grafico(righe, labels, colori, divergente=False, na=False):
    fig = go.Figure()
    names = [f"{r['domanda']} · {r['prodotto']} (n={r['n']}" +
             (f", N/A={r['na']}" if na else '') + ')' for r in righe]
    for i, (nome, colore) in enumerate(zip(labels, colori)):
        basi, larghezze, testi, hover = [], [], [], []
        for r in righe:
            p = r['p']
            inizio = -p[0]-p[1]-p[2]/2 if divergente else 0
            basi.append(inizio+sum(p[:i]))
            larghezze.append(p[i])
            testi.append(f'{p[i]:.0f}%' if p[i] >= 10 else '')
            hover.append([r['counts'][i], r['n'], p[i]])
        fig.add_bar(y=names, x=larghezze, base=basi, orientation='h',
                    name=f'{i+1} · {nome}', marker_color=colore, text=testi,
                    textposition='inside', insidetextanchor='middle',
                    textfont={'color': 'white' if (i == 4 or (divergente and i == 0) or (not divergente and i == 3)) else '#18212B'},
                    customdata=hover,
                    hovertemplate='%{customdata[0]} su %{customdata[1]} · %{customdata[2]:.1f}%<extra>%{fullData.name}</extra>')
    fig.update_layout(barmode='overlay', height=max(250, 145+36*len(righe)),
                      margin=dict(l=12, r=12, t=15, b=55),
                      legend=dict(orientation='h', yanchor='top', y=-0.14, x=0, font=dict(size=10)),
                      yaxis=dict(autorange='reversed', categoryorder='array', categoryarray=names, automargin=True),
                      xaxis=dict(range=[-100,100] if divergente else [0,100],
                                 tickvals=[-100,-50,0,50,100] if divergente else [0,25,50,75,100],
                                 ticktext=['100%','50%','0','50%','100%'] if divergente else ['0%','25%','50%','75%','100%'],
                                 title='Disaccordo ←   → Accordo' if divergente else '% delle risposte valide',
                                 zeroline=divergente, zerolinecolor='#999999'))
    return fig


def tabella_distribuzioni(righe, na=False, accordo=False):
    out = []
    for r in righe:
        item = {'Aspetto': r['domanda'], 'Prodotto': r['prodotto'], 'N valido': r['n']}
        for i, (c,p) in enumerate(zip(r['counts'],r['p']), 1):
            item[str(i)] = f'{c} ({p:.1f}%)' if r['n'] else '—'
        if na:
            item['N/A (n)'] = r['na']
        if accordo:
            item['Accordo 4–5'] = f"{r['p'][3]+r['p'][4]:.1f}%" if r['n'] else '—'
        out.append(item)
    return pd.DataFrame(out)


def csv_bytes(df):
    # Evita l'interpretazione di testo libero come formula quando si apre in Excel.
    safe = df.copy()
    for c in TESTI_APERTI:
        if c in safe:
            safe[c] = safe[c].map(lambda v: "'"+v if isinstance(v,str) and v.lstrip().startswith(('=', '+', '-', '@')) else v)
    return safe.to_csv(index=False).encode('utf-8-sig')


def accesso_ricercatore():
    try:
        password = str(st.secrets['ADMIN_PASSWORD'])
    except Exception:
        st.error('Configura ADMIN_PASSWORD nei Secrets di Streamlit.')
        return False
    if len(password) < 12:
        st.error('Configura una password ricercatore di almeno 12 caratteri.')
        return False
    if st.session_state.get('ricercatore_ok', False):
        return True
    with st.form('accesso'):
        fornita = st.text_input('Password ricercatore', type='password', key='password_input')
        accedi = st.form_submit_button('Accedi', type='primary')
    if accedi:
        if hmac.compare_digest(fornita.encode('utf-8'), password.encode('utf-8')):
            st.session_state['ricercatore_ok'] = True
            st.rerun()
        else:
            st.error('Password non corretta.')
    return False


def vista_admin(tipo):
    st.session_state['vista_admin'] = tipo


def logout():
    for k in ('ricercatore_ok','vista_admin','password_input'):
        st.session_state.pop(k, None)


def mostra_omissioni(df, prodotti):
    st.subheader('Aspetti lasciati fuori e motivazioni')
    righe = []
    for a in prodotti:
        gruppo = df.loc[df['prodotto'].eq(a), 'omissione']
        si, no = int(gruppo.eq(True).sum()), int(gruppo.eq(False).sum())
        n = si+no
        righe.append({'Prodotto': a, 'N': n, 'Sì': si, 'No': no,
                      'Sì (%)': f'{100*si/n:.1f}%' if n else '—'})
    st.dataframe(pd.DataFrame(righe), hide_index=True, use_container_width=True)
    note = df.loc[df['omissione'].eq(True), ['id','prodotto','omissione_testo']]
    st.caption('Quale aspetto? Perché? (solo chi ha risposto Sì)')
    st.dataframe(note, hide_index=True, use_container_width=True)


def mostra_testi(df, titolo, campo):
    st.subheader(titolo)
    st.dataframe(df[['id', 'prodotto', campo]].rename(columns={'id':'ID', 'prodotto':'Prodotto', campo:'Risposta'}), hide_index=True, use_container_width=True)


def dashboard_utenti(df, prodotti):
    st.caption('Barre divergenti: livelli 1–2 a sinistra, 3 centrato, 4–5 a destra. n = risposte valide.')
    for i, (k, domanda) in enumerate(UTENTI.items(), 1):
        st.subheader(f'{i}. {domanda}')
        righe = righe_distribuzione(df, {k: ''}, prodotti)
        # Etichette compatte: il testo completo è già nel titolo.
        for r in righe:
            r['domanda'] = 'Prodotto'
        st.plotly_chart(grafico(righe, ACCORDO, COLORI_ACCORDO, divergente=True),
                        key='utenti_'+k, use_container_width=True)
        with st.expander('Frequenze e percentuali'):
            st.dataframe(tabella_distribuzioni(righe, accordo=True).drop(columns='Aspetto'),
                         hide_index=True, use_container_width=True)
        if k == 'q4':
            mostra_testi(df, '4.a Quali elementi sono risultati più efficaci?', 'q4a')
            mostra_testi(df, '4.b Quali elementi sono risultati meno efficaci?', 'q4b')
    mostra_omissioni(df, prodotti)
    mostra_testi(df, CONSEGNA, 'consegna_percepita')


def dashboard_comunicatori(df, prodotti):
    for indice, (titolo, domande, labels, colori, na) in enumerate([
        ('1. Difficoltà del processo', DIFF, DIFFICOLTA, COLORI_DIFFICOLTA, False),
        ('2. Influenza del ruolo assegnato', INFL, INFLUENZA, COLORI_INFLUENZA, False),
    ]):
        st.subheader(titolo)
        if na:
            st.caption('N/A esclusi dal denominatore delle percentuali e conteggiati separatamente. Una riga senza risposte valide resta vuota.')
        else:
            st.caption(f'Distribuzioni percentuali: 1 = {labels[0]} · 5 = {labels[-1]}.')
        righe = righe_distribuzione(df, domande, prodotti, na=na)
        st.plotly_chart(grafico(righe, labels, colori, na=na), key='com_'+str(indice), use_container_width=True)
        with st.expander('Frequenze e percentuali'):
            st.dataframe(tabella_distribuzioni(righe, na=na), hide_index=True, use_container_width=True)
    mostra_omissioni(df, prodotti)
    st.subheader(SCELTE)
    st.caption('Non applicabile (N/A) è conteggiato separatamente ed escluso dal denominatore delle percentuali 1–5.')
    righe = righe_distribuzione(df, {'scelte_individuali':'Prodotto'}, prodotti, na=True)
    st.plotly_chart(grafico(righe, ACCORDO, COLORI_ACCORDO, divergente=True, na=True), key='com_scelte', use_container_width=True)
    with st.expander('Frequenze e percentuali'):
        st.dataframe(tabella_distribuzioni(righe, na=True, accordo=True).drop(columns='Aspetto'), hide_index=True, use_container_width=True)


def ricercatore():
    st.title('Dashboard ricercatore')
    if not accesso_ricercatore():
        return
    st.sidebar.button('Esci dalla dashboard', on_click=logout)
    tipo = st.session_state.get('vista_admin', 'UTENTI')
    pulsanti_percorso(vista_admin, attivo=tipo, prefisso='admin')
    st.subheader(f'Risultati live · {tipo}')
    live = st.sidebar.toggle('Aggiornamento automatico (5 secondi)', value=True)
    opzioni = PRODOTTI[tipo]
    prodotti = st.sidebar.multiselect('Prodotti da confrontare', opzioni, default=opzioni, key='filtro_v2_'+tipo)

    @st.fragment(run_every='5s' if live else None)
    def risultati():
        if not st.session_state.get('ricercatore_ok', False):
            return
        st.button('Aggiorna ora', key='aggiorna_'+tipo)
        try:
            df = leggi_risposte(client(), tipo)
        except Exception:
            st.error('Lettura Supabase non riuscita. Controlla Secrets, tabelle e permessi; riprova.')
            return
        st.caption('Ultima lettura: '+datetime.now(ZoneInfo('Europe/Rome')).strftime('%d/%m/%Y %H:%M:%S'))
        valide = df.loc[df['prodotto'].isin(opzioni)]
        escluse = len(df) - len(valide)
        cols = st.columns(1 + len(opzioni))
        cols[0].metric('Risposte totali', len(valide))
        if escluse:
            st.caption(f'{escluse} risposte storiche con prodotto non più ammesso: escluse da conteggi e grafici, conservate nel CSV completo.')
        for col, a in zip(cols[1:], opzioni):
            col.metric(f'Prodotto {a}', int(df['prodotto'].eq(a).sum()))
        st.download_button('Scarica tutte le risposte '+tipo.lower()+' (CSV)', csv_bytes(df),
                           file_name=f'{TABELLE[tipo]}.csv', mime='text/csv', on_click='ignore', key='csv_'+tipo)
        selezione = valide.loc[valide['prodotto'].isin(prodotti)]
        if not prodotti:
            st.info('Seleziona almeno un prodotto.')
        elif selezione.empty:
            st.info('Non sono ancora arrivate risposte per i prodotti selezionati.')
        else:
            if tipo == 'UTENTI':
                dashboard_utenti(selezione, prodotti)
            else:
                dashboard_comunicatori(selezione, prodotti)
        with st.expander('Ultime 20 risposte (prodotti selezionati)'):
            st.dataframe(selezione.tail(20).iloc[::-1], hide_index=True, use_container_width=True)
    risultati()


def main():
    admin = st.query_params.get('vista') == 'ricercatore'
    st.set_page_config(page_title='Laboratorio – Questionari', layout='wide' if admin else 'centered')
    if admin:
        ricercatore()
    else:
        questionario()


if __name__ == '__main__':
    main()
