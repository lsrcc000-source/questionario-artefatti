"""Questionari del laboratorio e dashboard live riservata al ricercatore."""
import hmac
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from supabase import create_client

ARTEFATTI = ['A', 'B', 'C']
TABELLE = {'Riceventi': 'risposte_riceventi', 'Produttori': 'risposte_produttori'}
ACCORDO = ['Per niente d’accordo', 'Poco d’accordo', 'Né d’accordo né in disaccordo',
           'Abbastanza d’accordo', 'Completamente d’accordo']
DIFFICOLTA = ['Per niente difficile', 'Poco difficile', 'Moderatamente difficile',
              'Abbastanza difficile', 'Molto difficile']
INFLUENZA = ['Per niente', 'Poco', 'Moderatamente', 'Abbastanza', 'Molto']
RICEVENTI = {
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
COMUNI = ['id', 'created_at', 'submission_id', 'artefatto']
COLONNE = {
    'Riceventi': COMUNI + ['q1', 'q2', 'ruolo_percepito', 'q3', 'q4', 'q5', 'omissione', 'omissione_testo'],
    'Produttori': COMUNI + list(DIFF) + list(INFL) + ['omissione', 'omissione_testo'],
}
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


def legenda(labels, na=False):
    testo = ' · '.join(f'{i} = {v}' for i, v in enumerate(labels, 1))
    st.caption(testo + (' · N/A = Non applicabile' if na else ''))


def scala(testo, key, na=False):
    return st.radio(testo, [1, 2, 3, 4, 5, 0] if na else [1, 2, 3, 4, 5],
                    format_func=lambda x: 'N/A' if x == 0 else str(x),
                    horizontal=True, index=None, key=key)


def domanda_omissione(testo, dettaglio, prefix):
    scelta = st.radio(testo, ['Sì', 'No'], index=None, horizontal=True, key=prefix+'om')
    nota = st.text_area(dettaglio, max_chars=2000, key=prefix+'om_testo', height=90,
                        help='Compila soltanto se hai risposto Sì. Non inserire nomi o dati personali.')
    return (None if scelta is None else scelta == 'Sì'), nota.strip()


def form_riceventi(prefix):
    st.write('Valuta l’artefatto che stai osservando.')
    artefatto = st.radio("Sto guardando l'artefatto:", ARTEFATTI, index=None,
                         horizontal=True, key=prefix+'artefatto')
    st.divider()
    st.markdown('**Indica il tuo grado di accordo con le seguenti affermazioni.**')
    legenda(ACCORDO)
    dati = {'artefatto': artefatto}
    for i, (k, testo) in enumerate(RICEVENTI.items(), 1):
        dati[k] = scala(f'{i}. {testo}', prefix+k)
        if k == 'q2':
            dati['ruolo_percepito'] = st.text_input('2a. Qual è il ruolo di chi parla?',
                max_chars=500, key=prefix+'ruolo', help='Se non riesci a riconoscerlo, scrivi «Non identificabile».').strip()
    st.divider()
    dati['omissione'], dati['omissione_testo'] = domanda_omissione(
        '6. È stato lasciato fuori qualche aspetto?', '6a. Se sì, quale?', prefix)
    return dati


def form_produttori(prefix):
    st.write('Rifletti sul processo di realizzazione dell’artefatto del tuo gruppo.')
    dati = {'artefatto': st.radio("Ho prodotto l'artefatto:", ARTEFATTI, index=None,
                                  horizontal=True, key=prefix+'artefatto')}
    st.divider()
    st.subheader('1. Quanto è stato difficile affrontare ciascuno di questi aspetti?')
    legenda(DIFFICOLTA, na=True)
    for k, testo in DIFF.items():
        dati[k] = scala(testo, prefix+k, na=True)
    st.divider()
    st.subheader('2. Quanto il ruolo assegnato al tuo gruppo ti ha condizionato nelle varie scelte?')
    legenda(INFLUENZA)
    for k, testo in INFL.items():
        dati[k] = scala(testo, prefix+k)
    st.divider()
    dati['omissione'], dati['omissione_testo'] = domanda_omissione(
        '3. Hai lasciato fuori qualcosa?', '3a. Se sì, che cosa?', prefix)
    return dati


def valida(tipo, dati):
    if dati.get('artefatto') not in ARTEFATTI:
        return 'Seleziona l’artefatto A, B o C.'
    campi = RICEVENTI if tipo == 'Riceventi' else {**DIFF, **INFL}
    for k, testo in campi.items():
        opzioni = range(0, 6) if k in DIFF else range(1, 6)
        if type(dati.get(k)) is not int or dati[k] not in opzioni:
            return f'Completa la risposta: {testo}'
    if tipo == 'Riceventi' and not dati.get('ruolo_percepito', '').strip():
        return 'Indica il ruolo di chi parla (oppure scrivi «Non identificabile»).'
    if type(dati.get('omissione')) is not bool:
        return 'Rispondi Sì o No alla domanda sugli aspetti lasciati fuori.'
    if dati['omissione'] and not dati.get('omissione_testo', '').strip():
        return 'Specifica che cosa è stato lasciato fuori.'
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
        st.caption('Riceventi: valutazione dell’artefatto osservato. Produttori: valutazione del processo di produzione.')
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
        dati = form_riceventi(prefix) if tipo == 'Riceventi' else form_produttori(prefix)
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


def righe_distribuzione(df, domande, artefatti, na=False):
    righe = []
    for k, domanda in domande.items():
        for a in artefatti:
            n, counts, p, non_app = distribuzione(df.loc[df['artefatto'].eq(a), k], na)
            righe.append({'domanda': domanda, 'artefatto': a, 'n': n, 'counts': counts,
                          'p': p, 'na': non_app})
    return righe


def grafico(righe, labels, colori, divergente=False, na=False):
    fig = go.Figure()
    names = [f"{r['domanda']} · {r['artefatto']} (n={r['n']}" +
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
        item = {'Aspetto': r['domanda'], 'Artefatto': r['artefatto'], 'N valido': r['n']}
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
    for c in ('ruolo_percepito', 'omissione_testo'):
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


def mostra_omissioni(df, artefatti):
    st.subheader('Aspetti lasciati fuori')
    righe = []
    for a in artefatti:
        gruppo = df.loc[df['artefatto'].eq(a), 'omissione']
        si, no = int(gruppo.eq(True).sum()), int(gruppo.eq(False).sum())
        n = si+no
        righe.append({'Artefatto': a, 'N': n, 'Sì': si, 'No': no,
                      'Sì (%)': f'{100*si/n:.1f}%' if n else '—'})
    st.dataframe(pd.DataFrame(righe), hide_index=True, use_container_width=True)
    note = df.loc[df['omissione'].eq(True), ['id','artefatto','omissione_testo']]
    st.caption('Risposte aperte (solo chi ha risposto Sì)')
    st.dataframe(note, hide_index=True, use_container_width=True)


def dashboard_riceventi(df, artefatti):
    st.caption('Barre divergenti: livelli 1–2 a sinistra, 3 centrato, 4–5 a destra. n = risposte valide.')
    for i, (k, domanda) in enumerate(RICEVENTI.items(), 1):
        st.subheader(f'{i}. {domanda}')
        righe = righe_distribuzione(df, {k: ''}, artefatti)
        # Etichette compatte: il testo completo è già nel titolo.
        for r in righe:
            r['domanda'] = 'Artefatto'
        st.plotly_chart(grafico(righe, ACCORDO, COLORI_ACCORDO, divergente=True),
                        key='ricev_'+k, use_container_width=True)
        with st.expander('Frequenze e percentuali'):
            st.dataframe(tabella_distribuzioni(righe, accordo=True).drop(columns='Aspetto'),
                         hide_index=True, use_container_width=True)
        if k == 'q2':
            st.caption('Ruolo percepito – risposte aperte')
            st.dataframe(df[['id','artefatto','ruolo_percepito']], hide_index=True, use_container_width=True)
    mostra_omissioni(df, artefatti)


def dashboard_produttori(df, artefatti):
    for titolo, domande, labels, colori, na in [
        ('1. Difficoltà del processo', DIFF, DIFFICOLTA, COLORI_DIFFICOLTA, True),
        ('2. Influenza del ruolo assegnato', INFL, INFLUENZA, COLORI_INFLUENZA, False),
    ]:
        st.subheader(titolo)
        if na:
            st.caption('N/A esclusi dal denominatore delle percentuali e conteggiati separatamente. Una riga senza risposte valide resta vuota.')
        else:
            st.caption('Distribuzioni percentuali dal livello 1 (per niente) al 5 (molto).')
        righe = righe_distribuzione(df, domande, artefatti, na=na)
        st.plotly_chart(grafico(righe, labels, colori, na=na), key='prod_'+str(na), use_container_width=True)
        with st.expander('Frequenze e percentuali'):
            st.dataframe(tabella_distribuzioni(righe, na=na), hide_index=True, use_container_width=True)
    mostra_omissioni(df, artefatti)


def ricercatore():
    st.title('Dashboard ricercatore')
    if not accesso_ricercatore():
        return
    st.sidebar.button('Esci dalla dashboard', on_click=logout)
    tipo = st.session_state.get('vista_admin', 'Riceventi')
    pulsanti_percorso(vista_admin, attivo=tipo, prefisso='admin')
    st.subheader(f'Risultati live · {tipo}')
    live = st.sidebar.toggle('Aggiornamento automatico (5 secondi)', value=True)
    artefatti = st.sidebar.multiselect('Artefatti da confrontare', ARTEFATTI, default=ARTEFATTI, key='filtro_'+tipo)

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
        cols = st.columns(4)
        cols[0].metric('Risposte totali', len(df))
        for col, a in zip(cols[1:], ARTEFATTI):
            col.metric(f'Artefatto {a}', int(df['artefatto'].eq(a).sum()))
        st.download_button('Scarica tutte le risposte '+tipo.lower()+' (CSV)', csv_bytes(df),
                           file_name=f'{TABELLE[tipo]}.csv', mime='text/csv', on_click='ignore', key='csv_'+tipo)
        selezione = df.loc[df['artefatto'].isin(artefatti)]
        if not artefatti:
            st.info('Seleziona almeno un artefatto.')
        elif selezione.empty:
            st.info('Non sono ancora arrivate risposte per gli artefatti selezionati.')
        else:
            if tipo == 'Riceventi':
                dashboard_riceventi(selezione, artefatti)
            else:
                dashboard_produttori(selezione, artefatti)
        with st.expander('Ultime 20 risposte (artefatti selezionati)'):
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
