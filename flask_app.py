from flask import Flask, request, redirect, url_for
from db import DB
import os
import html

app = Flask(__name__, static_folder='.')


def render_nav():
    return ('<nav class="nav">'
            '<a class="nav-button" href="/view">View Tables</a>'
            '<a class="nav-button" href="/insert_result">Insert Result</a>'
            '<a class="nav-button" href="/bulk_athletes">Bulk Insert Athletes</a>'
            '<a class="nav-button" href="/report">Generate Report</a>'
            '<a class="nav-button" href="/country_rank">Country Rank</a>'
            '</nav>')


def render_page(title, body_html):
        css = '''
            :root{--bg:#0b1220;--card:#0f1724;--muted:#9aa6b2;--accent:#5dd0ff;--btn:#1f8fff;--surface:#0b1220}
            body{font-family:Segoe UI, Tahoma, Arial; background:var(--bg); color:#e6f0ff;margin:0}
            .container{max-width:1200px;margin:20px auto;padding:18px}
            header{display:flex;align-items:center;justify-content:space-between}
            h1{font-size:28px;margin:0;color:var(--accent)}
            .card{background:var(--card);padding:18px;border-radius:10px;box-shadow:0 6px 18px rgba(0,0,0,0.6);margin-top:16px}
            .nav{display:flex;gap:12px;margin-top:12px}
            .nav-button{background:transparent;color:var(--accent);border:1px solid rgba(255,255,255,0.06);padding:8px 12px;border-radius:8px;text-decoration:none;font-weight:600}
            .nav-button:hover{background:rgba(255,255,255,0.02)}
            .form-row{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:8px}
            label{display:block;font-weight:600;margin-bottom:6px;color:#dceffd}
            input[type=text], input[type=password], textarea, select{padding:10px;border:1px solid rgba(255,255,255,0.06);border-radius:8px;width:100%;background:#06111b;color:#e8f6ff}
            textarea{min-height:120px}
            .grid{display:grid;grid-template-columns:1fr 1fr;gap:12px}
            table{width:100%;border-collapse:collapse;margin-top:12px;background:transparent}
            th,td{padding:10px;border-bottom:1px solid rgba(255,255,255,0.03);text-align:left}
            th{background:rgba(255,255,255,0.02);color:var(--accent);position:sticky;top:0}
            .muted{color:var(--muted);font-size:13px}
            .btn{background:var(--btn);color:white;padding:10px 14px;border-radius:8px;border:none;cursor:pointer}
            .table-wrapper{max-height:60vh;overflow:auto;border-radius:8px;padding:6px;background:linear-gradient(180deg, rgba(255,255,255,0.01), rgba(255,255,255,0.02));}
            .small-card{background:rgba(255,255,255,0.02);padding:12px;border-radius:8px}
        '''
        return f"""
        <html>
        <head>
            <meta charset='utf-8'/>
            <meta name='viewport' content='width=device-width,initial-scale=1'/>
            <title>{html.escape(title)}</title>
            <style>{css}</style>
        </head>
        <body>
            <div class='container'>
                <header>
                    <h1>Olympics DB — Flask UI</h1>
                </header>
                {render_nav()}
                <div class='card'>
                    {body_html}
                </div>
            </div>
        </body>
        </html>
        """


@app.route('/')
def index():
        # Redirect root to the main view page; Quick Actions removed per UI request
        return redirect(url_for('view_tables'))





@app.route('/view')
def view_tables():
    table = request.args.get('table', '')
    # try to get real table list from information_schema; fall back to a sensible default list
    try:
        db_meta = DB(host='127.0.0.1', user='root', password='Tevin987?', database='information_schema')
        ok_meta, msg_meta = db_meta.connect()
        if ok_meta:
            df_tables = db_meta.query_df("SELECT TABLE_NAME FROM TABLES WHERE TABLE_SCHEMA = %s ORDER BY TABLE_NAME", ('Olympics_DB',))
            tables = df_tables['TABLE_NAME'].tolist() if not df_tables.empty else []
            db_meta.close()
        else:
            tables = ['Country','Olympic_Game','Sport','Event_Location','Athlete','Official','Event','Participation','Athlete_Nationality','Event_Officials','Result','Medal_Summary']
    except Exception:
        tables = ['Country','Olympic_Game','Sport','Event_Location','Athlete','Official','Event','Participation','Athlete_Nationality','Event_Officials','Result','Medal_Summary']

    if not table:
        links = ''.join([f"<div><a class='nav-button' href='/view?table={html.escape(t)}'>{html.escape(t)}</a></div>" for t in tables])
        body = f"<h3>View Tables</h3><p class='muted'>Click a table to view rows.</p><div class='grid'>{links}</div>"
        return render_page('View Tables', body)

    # connection params from query string (optional) - only host/user allowed now
    host = request.args.get('host','127.0.0.1')
    user = request.args.get('user','root')
    # ignore password/database supplied externally; use internal defaults
    database = 'Olympics_DB'
    # validate table name against discovered list to avoid injection
    if table not in tables:
        return render_page('View Tables', f'<p>Invalid table name: {html.escape(table)}</p>')

    db = DB(host=host, user=user, password='Tevin987?', database=database)
    ok, msg = db.connect()
    if not ok:
        return render_page('View Tables', f'<p>Connection error: {html.escape(msg)}</p>')
    try:
        # retrieve all rows for the table (beware very large tables)
        df = db.query_df(f'SELECT * FROM {table}')
        if df.empty:
            tbl_html = '<p class="muted">No rows found.</p>'
        else:
            # use pandas' to_html but ensure no surrounding bytes issues
            tbl_html = df.to_html(index=False, escape=True, classes='data-table')
            # wrap in a scrollable container so very tall tables remain usable
            tbl_html = f"<div class='table-wrapper'>{tbl_html}</div>"
        body = f"<h3>Table: {html.escape(table)}</h3>" + tbl_html + "<p><a href='/view' class='nav-button' style='margin-top:12px;display:inline-block'>Back to table list</a></p>"
        return render_page(f'Table {table}', body)
    except Exception as e:
        return render_page('View Tables', f'<p>Error querying table: {html.escape(str(e))}</p>')
    finally:
        db.close()


@app.route('/insert_result', methods=['GET','POST'])
def insert_result():
    if request.method == 'GET':
        body = '''
            <h3>Insert Result</h3>
            <p class="muted">Insert a new Result row. The application will update Medal_Summary similarly to your DB trigger.</p>
            <form method="post">
              <div class='grid'>
                <div><label>Result_ID</label><input name="result_id" type="text"></div>
                <div><label>Event_ID</label><input name="event_id" type="text"></div>
                <div><label>Medal</label><select name="medal"><option>Gold</option><option>Silver</option><option>Bronze</option><option>None</option></select></div>
                <div><label>Athlete_ID</label><input name="athlete_id" type="text"></div>
              </div>
                  <p class='muted'>DB connection uses server defaults (local development).</p>
              <p><button class='btn' type="submit">Insert</button></p>
            </form>
        '''
        return render_page('Insert Result', body)

    # POST
    try:
        result_id = int(request.form.get('result_id'))
    except Exception:
        return render_page('Insert Result', '<p>Invalid Result_ID</p>')
    try:
        event_id = int(request.form.get('event_id'))
    except Exception:
        return render_page('Insert Result', '<p>Invalid Event_ID</p>')
    medal = request.form.get('medal')
    if medal == 'None':
        medal = None
    try:
        athlete_id = int(request.form.get('athlete_id'))
    except Exception:
        return render_page('Insert Result', '<p>Invalid Athlete_ID</p>')
    # Use internal defaults for DB connection
    db = DB(host='127.0.0.1', user='root', password='Tevin987?', database='Olympics_DB')
    ok, msg = db.connect()
    if not ok:
        return render_page('Insert Result', f'<p>Connection error: {html.escape(msg)}</p>')
    try:
        ok2, msg2 = db.insert_result(result_id, event_id, medal, athlete_id)
        status_html = f"<p>{html.escape(msg2)}</p>"
        return render_page('Insert Result', status_html)
    finally:
        db.close()


@app.route('/bulk_athletes', methods=['GET','POST'])
def bulk_athletes():
    if request.method == 'GET':
        body = '''
            <h3>Bulk Insert Athletes (CSV)</h3>
            <p class="muted">Paste CSV rows (no header). Each row inserts one Athlete row; columns map as shown below.</p>
            <div class='small-card'>
                <strong>CSV column mapping (no header)</strong>
                <ol>
                    <li>First_Name (string)</li>
                    <li>Last_Name (string)</li>
                    <li>Gender (e.g. M, F or text)</li>
                    <li>DOB (YYYY-MM-DD)</li>
                    <li>Height (meters, float) — optional</li>
                    <li>Weight (kg, float) — optional</li>
                    <li>Country_ID (integer, must match an existing Country)</li>
                </ol>
                <p class='muted'>Example row: <code>John,Doe,M,1990-01-01,1.80,75,1</code></p>
            </div>
            <form method="post" onsubmit="return validateCSV();">
              <div><label>CSV</label><textarea id="csv-input" name="csv" rows="10" cols="80"></textarea></div>
              <div id="csv-errors" class="small-card muted" style="margin-top:8px"></div>
              <p class='muted'>DB connection uses server defaults (local development).</p>
              <p><button class='btn' type="submit">Run Bulk Insert</button></p>
            </form>
            <script>
            function validateCSV(){
                const txt = document.getElementById('csv-input').value.trim();
                const errDiv = document.getElementById('csv-errors');
                errDiv.innerHTML = '';
                if(!txt){ errDiv.innerHTML = '<p class="muted">CSV is empty</p>'; return false; }
                const lines = txt.split(/\r?\n/);
                const errors = [];
                const dateRe = /^\d{4}-\d{2}-\d{2}$/;
                for(let i=0;i<lines.length;i++){
                    const line = lines[i].trim();
                    if(!line) continue; // skip empty lines
                    const cols = line.split(',');
                    if(cols.length !== 7){ errors.push(`Line ${i+1}: expected 7 columns, got ${cols.length}`); continue; }
                    const dob = cols[3].trim();
                    if(!dateRe.test(dob)) errors.push(`Line ${i+1}: DOB must be YYYY-MM-DD`);
                    const height = cols[4].trim();
                    if(height && isNaN(Number(height))) errors.push(`Line ${i+1}: Height must be a number or empty`);
                    const weight = cols[5].trim();
                    if(weight && isNaN(Number(weight))) errors.push(`Line ${i+1}: Weight must be a number or empty`);
                    const cid = cols[6].trim();
                    if(!/^\d+$/.test(cid)) errors.push(`Line ${i+1}: Country_ID must be an integer`);
                }
                if(errors.length){
                    errDiv.innerHTML = '<strong>Errors:</strong><ul>' + errors.map(e=>`<li>${e}</li>`).join('') + '</ul>';
                    return false;
                }
                return true;
            }
            </script>
        '''
        return render_page('Bulk Insert Athletes', body)

    # POST
    csv_text = request.form.get('csv','')
    # Use internal defaults for DB connection
    db = DB(host='127.0.0.1', user='root', password='Tevin987?', database='Olympics_DB')
    ok, msg = db.connect()
    if not ok:
        return render_page('Bulk Insert Athletes', f'<p>Connection error: {html.escape(msg)}</p>')
    try:
        ok2, msg2 = db.bulk_insert_athletes_from_csv_text(csv_text)
        return render_page('Bulk Insert Athletes', f'<p>{html.escape(msg2)}</p>')
    finally:
        db.close()


@app.route('/report', methods=['GET','POST'])
def report():
    if request.method == 'GET':
        body = '''
            <h3>Generate Report</h3>
            <p class="muted">Generate a summary report for a game year and optional region.</p>
            <form method="post">
              <div class='grid'>
                <div><label>Year</label><input name="year" value="2024"></div>
                <div><label>Region</label><input name="region" value=""></div>
              </div>
                                <p class='muted'>DB connection uses server defaults (local development).</p>
              <p><button class='btn' type="submit">Generate</button></p>
            </form>
        '''
        return render_page('Generate Report', body)
    year = int(request.form.get('year'))
    region = request.form.get('region','')
    # Use internal defaults for DB connection
    db = DB(host='127.0.0.1', user='root', password='Tevin987?', database='Olympics_DB')
    ok, msg = db.connect()
    if not ok:
        return render_page('Generate Report', f'<p>Connection error: {html.escape(msg)}</p>')
    try:
        rpt = db.generate_report(year, region)
        body = f'<h3>Report for {year} / region: {html.escape(region)}</h3>' + \
               f'<p>Total Medals: {rpt.get("total_medals")}</p>' + \
               f'<p>Top Country: {html.escape(rpt.get("top_country",""))} (Golds: {rpt.get("gold_medal_count")})</p>'
        return render_page('Generate Report', body)
    finally:
        db.close()


@app.route('/country_rank', methods=['GET','POST'])
def country_rank():
    if request.method == 'GET':
        body = '''
            <h3>Get Country Rank</h3>
            <p class="muted">Enter a Game Year and Country ID to get that country's rank for the year.</p>
            <form method="post">
              <div class='grid'>
                <div><label>Country_ID</label><input name="country_id" type="text"></div>
                <div><label>Year</label><input name="year" value="2024" type="text"></div>
              </div>
              <p class='muted'>DB connection uses server defaults (local development).</p>
              <p><button class='btn' type="submit">Get Rank</button></p>
            </form>
        '''
        return render_page('Country Rank', body)

    # POST
    try:
        country_id = int(request.form.get('country_id'))
    except Exception:
        return render_page('Country Rank', '<p>Invalid Country_ID</p>')
    try:
        year = int(request.form.get('year'))
    except Exception:
        return render_page('Country Rank', '<p>Invalid Year</p>')

    db = DB(host='127.0.0.1', user='root', password='Tevin987?', database='Olympics_DB')
    ok, msg = db.connect()
    if not ok:
        return render_page('Country Rank', f'<p>Connection error: {html.escape(msg)}</p>')
    try:
        rank = db.get_country_rank(country_id, year)
        if rank is None:
            body = f'<p>No ranking data for Country ID {html.escape(str(country_id))} in {html.escape(str(year))}.</p>'
        else:
            body = f'<h3>Country {html.escape(str(country_id))} rank in {html.escape(str(year))}</h3><p>Rank: {html.escape(str(rank))}</p>'
        return render_page('Country Rank', body)
    finally:
        db.close()


if __name__ == '__main__':
    # allow overriding port via env var so we can start multiple instances if needed
    port = int(os.environ.get('FLASK_PORT', '8502'))
    app.run(host='127.0.0.1', port=port)
