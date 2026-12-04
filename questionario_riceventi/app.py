import hmac
from datetime import datetime
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from supabase import create_client

DOMANDE = {
    'q1': '1. Il messaggio centrale dell’artefatto è immediatamente comprensibile.',
    'q2': '2. La posizione assunta dal gruppo rispetto alla questione geografica emerge chiaramente.',
}
ARTEFATTI = ['A', 'B', 'C']
SCALA = ['Per niente d’accordo', 'Poco d’accordo', 'Né d’accordo né in disaccordo',
         'Abbastanza d’accordo', 'Completamente d’accordo']
COLORI = ['#AD454A', '#E4A5A1', '#BFC5CB', '#91C6B3', '#247B65']
COLONNE = ['id', 'created_at', 'artefatto', 'q1', 'q2']


def client():
    return create_client(st.secrets['SUPABASE_URL'], st.secrets['SUPABASE_KEY'])


def questionario():
    st.title('Questionario di valutazione')
    st.write('Indica il tuo grado di accordo con ciascuna affermazione.')
    if st.session_state.get('inviato', False):
        st.success('Risposte registrate. Grazie per la partecipazione!')
        return
    with st.form('questionario'):
        artefatto = st.radio("Sto guardando l'artefatto:", ARTEFATTI, index=None, horizontal=True)
        st.caption(' · '.join(f'{i} = {label}' for i, label in enumerate(SCALA, 1)))
        risposte = {}
        for q, testo in DOMANDE.items():
            risposte[q] = st.radio(testo, [1, 2, 3, 4, 5], index=None, horizontal=True, key=q)
        invia = st.form_submit_button('Invia risposte', type='primary')
    if invia:
        if artefatto is None or any(v is None for v in risposte.values()):
            st.warning('Seleziona un artefatto e rispondi a entrambe le domande.')
            return
        try:
            client().table('risposte').insert({'artefatto': artefatto, **risposte}).execute()
        except Exception:
            st.error('Salvataggio non confermato. Contatta il responsabile del questionario.')
        else:
            st.session_state['inviato'] = True
            st.rerun()


def leggi_risposte(db):
    # Paginazione per ID: non troncare le risposte al limite API di Supabase.
    righe, ultimo = [], 0
    while True:
        pagina = (db.table('risposte').select(','.join(COLONNE))
                  .gt('id', ultimo).order('id').limit(500).execute().data)
        if not pagina:
            break
        righe.extend(pagina)
        ultimo = pagina[-1]['id']
    return pd.DataFrame(righe, columns=COLONNE)


def distribuzioni(df, domanda, artefatti):
    risultati = []
    for a in artefatti:
        valori = df.loc[df['artefatto'] == a, domanda]
        conteggi = [int((valori == i).sum()) for i in range(1, 6)]
        n = sum(conteggi)
        percentuali = [100 * c / n if n else 0 for c in conteggi]
        risultati.append((a, n, conteggi, percentuali))
    return risultati


def grafico(df, domanda, artefatti):
    dati = distribuzioni(df, domanda, artefatti)
    labels = [f'{a} (n={n})' for a, n, _, _ in dati]
    fig = go.Figure()
    for i, (nome, colore) in enumerate(zip(SCALA, COLORI)):
        basi, larghezze, testi, hover = [], [], [], []
        for a, n, conteggi, p in dati:
            inizio = -p[0] - p[1] - p[2] / 2
            basi.append(inizio + sum(p[:i]))
            larghezze.append(p[i])
            testi.append(f'{p[i]:.0f}%' if p[i] >= 9 else '')
            hover.append([a, conteggi[i], p[i], n])
        fig.add_bar(y=labels, x=larghezze, base=basi, orientation='h',
                    name=f'{i+1} · {nome}', marker_color=colore,
                    text=testi, textposition='inside', insidetextanchor='middle',
                    textfont={'color': 'white' if i in (0, 4) else '#18212B'},
                    customdata=hover,
                    hovertemplate='Artefatto %{customdata[0]}<br>%{customdata[1]} risposte su %{customdata[3]}<br>%{customdata[2]:.1f}%<extra>%{fullData.name}</extra>')
    fig.update_layout(barmode='overlay', height=175 + 55 * len(dati),
                      margin=dict(l=12, r=12, t=15, b=55),
                      legend=dict(orientation='h', y=-0.25, x=0, font=dict(size=10)),
                      yaxis=dict(autorange='reversed', categoryorder='array', categoryarray=labels),
                      xaxis=dict(range=[-100, 100], tickvals=[-100,-50,0,50,100],
                                 ticktext=['100%','50%','0','50%','100%'],
                                 title='Disaccordo                         Accordo', zeroline=True,
                                 zerolinewidth=1, zerolinecolor='#999999'))
    return fig


def accesso_ricercatore():
    try:
        password = str(st.secrets['ADMIN_PASSWORD'])
    except (KeyError, FileNotFoundError):
        st.error('Configura ADMIN_PASSWORD nei Secrets di Streamlit.')
        return False
    if len(password) < 12:
        st.error('Configura una password ricercatore di almeno 12 caratteri.')
        return False
    if st.session_state.get('ricercatore_ok', False):
        st.session_state.pop('password_input', None)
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


def ricercatore():
    st.title('Dashboard ricercatore')
    if not accesso_ricercatore():
        return
    if st.sidebar.button('Esci dalla dashboard'):
        st.session_state.pop('ricercatore_ok', None)
        st.rerun()
    live = st.sidebar.toggle('Aggiornamento automatico (5 secondi)', value=True)
    artefatti = st.sidebar.multiselect('Artefatti da confrontare', ARTEFATTI, default=ARTEFATTI)
    st.caption('Distribuzioni percentuali per artefatto. Il livello neutro è centrato sullo zero.')

    @st.fragment(run_every='5s' if live else None)
    def risultati():
        if not st.session_state.get('ricercatore_ok', False):
            return
        st.button('Aggiorna ora', key='aggiorna')
        try:
            df = leggi_risposte(client())
        except Exception:
            st.error('Impossibile leggere le risposte da Supabase. Verifica la connessione e i permessi.')
            return
        st.caption('Ultima lettura: ' + datetime.now(ZoneInfo('Europe/Rome')).strftime('%d/%m/%Y %H:%M:%S'))
        cols = st.columns(4)
        cols[0].metric('Risposte totali', len(df))
        for col, a in zip(cols[1:], ARTEFATTI):
            col.metric(f'Artefatto {a}', int((df['artefatto'] == a).sum()))
        senza = int((~df['artefatto'].isin(ARTEFATTI)).sum())
        if senza:
            st.info(f'{senza} risposte senza artefatto valido: incluse nel CSV ma escluse dai grafici.')
        if not artefatti:
            st.info('Seleziona almeno un artefatto per visualizzare i grafici.')
        elif df.empty:
            st.info('Non sono ancora arrivate risposte.')
        else:
            for q, titolo in DOMANDE.items():
                st.subheader(titolo)
                st.plotly_chart(grafico(df, q, artefatti), use_container_width=True, key=f'grafico_{q}')
                righe = []
                for a, n, counts, p in distribuzioni(df, q, artefatti):
                    righe.append({'Artefatto': a, 'N': n, **{str(i+1): f'{x:.1f}%' if n else '—' for i,x in enumerate(p)}, 'Accordo (4–5)': f'{p[3]+p[4]:.1f}%' if n else '—'})
                st.dataframe(pd.DataFrame(righe), hide_index=True, use_container_width=True)
        st.divider()
        st.download_button('Scarica tutte le risposte (CSV)', df.to_csv(index=False).encode('utf-8-sig'),
                           file_name='risposte_questionario.csv', mime='text/csv', on_click='ignore')
        with st.expander('Ultime 20 risposte'):
            st.dataframe(df.tail(20).iloc[::-1], hide_index=True, use_container_width=True)
    risultati()


def main():
    admin = st.query_params.get('vista') == 'ricercatore'
    st.set_page_config(page_title='Questionario di valutazione', layout='wide' if admin else 'centered')
    if admin:
        ricercatore()
    else:
        questionario()


if __name__ == '__main__':
    main()
