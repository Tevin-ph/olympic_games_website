import streamlit as st
import pandas as pd
from db import DB


st.set_page_config(page_title='Olympics DB UI', layout='wide')

st.title('Olympics_DB — Streamlit UI')

# Sidebar connection card (prefilled from pic + user's password)
st.sidebar.header('Connection')
host = st.sidebar.text_input('Host', value='127.0.0.1')
user = st.sidebar.text_input('User', value='root')
password = st.sidebar.text_input('Password', value='Tevin987?', type='password')
database = st.sidebar.text_input('Database', value='Olympics_DB')
auto_connect = st.sidebar.checkbox('Auto-connect with above credentials', value=True)
connect_btn = st.sidebar.button('Connect (manual)')

if 'db' not in st.session_state:
    st.session_state.db = None

# Try auto-connect once on load if enabled and not connected
if st.session_state.db is None and auto_connect:
    db_try = DB(host=host, user=user, password=password, database=database)
    ok, msg = db_try.connect()
    if ok:
        st.session_state.db = db_try
        st.sidebar.success('Connected (auto)')
    else:
        st.sidebar.warning('Auto-connect failed: ' + msg)

# Manual connect button (overrides auto)
if connect_btn:
    db = DB(host=host, user=user, password=password, database=database)
    ok, msg = db.connect()
    if ok:
        st.session_state.db = db
        st.sidebar.success(msg)
    else:
        st.sidebar.error(msg)

if st.session_state.db is None:
    st.info('Not connected. Use the sidebar to connect (defaults already filled from your settings).')
    st.stop()

db: DB = st.session_state.db

tabs = st.tabs(['View Tables', 'Insert Result', 'Bulk Insert Athletes', 'Generate Report', 'Utilities'])

with tabs[0]:
    st.subheader('View Tables')
    # try to load table list from DB, fall back to sensible defaults
    try:
        df_tables = db.query_df("SELECT TABLE_NAME FROM information_schema.TABLES WHERE TABLE_SCHEMA = %s", (db.cfg['database'],))
        tables = df_tables['TABLE_NAME'].tolist() if not df_tables.empty else ['Country','Olympic_Game','Sport','Event_Location','Athlete','Official','Event','Participation','Athlete_Nationality','Event_Officials','Result','Medal_Summary']
    except Exception:
        tables = ['Country','Olympic_Game','Sport','Event_Location','Athlete','Official','Event','Participation','Athlete_Nationality','Event_Officials','Result','Medal_Summary']
    sel = st.selectbox('Select table', tables)
    if st.button('Refresh'):
        try:
            df = db.query_df(f'SELECT * FROM {sel}')
            st.dataframe(df)
        except Exception as e:
            st.error(str(e))
    else:
        # initial display
        try:
            df = db.query_df(f'SELECT * FROM {sel} LIMIT 100')
            st.dataframe(df)
        except Exception as e:
            st.error(str(e))

with tabs[1]:
    st.subheader('Insert Result (with trigger-like Medal_Summary update)')
    with st.form('ins_result'):
        rid = st.number_input('Result_ID', min_value=1, value=1)
        event_id = st.number_input('Event_ID', min_value=1, value=1)
        medal = st.selectbox('Medal', ['Gold','Silver','Bronze','None'])
        athlete_id = st.number_input('Athlete_ID', min_value=1, value=1)
        submit = st.form_submit_button('Insert')
    if submit:
        ok, msg = db.insert_result(rid, event_id, medal if medal!='None' else None, athlete_id)
        if ok:
            st.success(msg)
        else:
            st.error(msg)

with tabs[2]:
    st.subheader('Bulk Insert Athletes')
    st.markdown('CSV format: First_Name,Last_Name,Gender,DOB(YYYY-MM-DD),Height,Weight,Country_ID')
    csv_text = st.text_area('Paste CSV here (no header) or upload file below')
    upload = st.file_uploader('Upload CSV', type=['csv'])
    if upload is not None and csv_text.strip() == '':
        csv_text = upload.getvalue().decode('utf-8')
    if st.button('Run Bulk Insert'):
        if not csv_text.strip():
            st.error('Provide CSV text or upload a CSV file')
        else:
            ok, msg = db.bulk_insert_athletes_from_csv_text(csv_text)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

with tabs[3]:
    st.subheader('Generate Olympic Report')
    col1, col2 = st.columns(2)
    with col1:
        year = st.number_input('Game Year', min_value=1800, max_value=2100, value=2024)
    with col2:
        region = st.text_input('Region (leave blank for all)', value='')
    if st.button('Generate'):
        try:
            rpt = db.generate_report(year, region.strip())
            st.metric('Total Medals', rpt['total_medals'])
            st.metric('Top Country (Golds)', rpt['top_country'], rpt['gold_medal_count'])
        except Exception as e:
            st.error(str(e))

with tabs[4]:
    st.subheader('Utilities')
    mgcol1, mgcol2 = st.columns(2)
    with mgcol1:
        medal_type = st.selectbox('Get Medal Value', ['Gold','Silver','Bronze','Other'])
        if st.button('Get Medal Value'):
            val = db.get_medal_value(medal_type if medal_type!='Other' else '')
            st.info(f'Medal value for {medal_type}: {val}')
    with mgcol2:
        cid = st.number_input('Country ID for Rank', min_value=1, value=1)
        yr = st.number_input('Year for Rank', min_value=1800, max_value=2100, value=2024)
        if st.button('Get Country Rank'):
            rank = db.get_country_rank(cid, yr)
            if rank is None:
                st.info('No data or country not ranked for that year')
            else:
                st.info(f'Country {cid} rank in {yr}: {rank}')

st.markdown('---')
st.caption('This Streamlit app mimics your MySQL triggers/procedures in Python. Use with caution on production data.')
