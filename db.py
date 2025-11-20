import mysql.connector
from mysql.connector import errorcode
import pandas as pd


class DB:
    def __init__(self, host='127.0.0.1', user='root', password='', database='Olympics_DB'):
        self.cfg = dict(host=host, user=user, password=password, database=database)
        self.conn = None

    def connect(self):
        try:
            self.conn = mysql.connector.connect(**self.cfg)
            return True, 'Connected'
        except mysql.connector.Error as err:
            if err.errno == errorcode.ER_ACCESS_DENIED_ERROR:
                return False, 'Access denied (check user/password)'
            elif err.errno == errorcode.ER_BAD_DB_ERROR:
                return False, 'Database does not exist'
            else:
                return False, str(err)

    def close(self):
        if self.conn:
            self.conn.close()

    def query_df(self, sql, params=None):
        cur = self.conn.cursor(dictionary=True)
        cur.execute(sql, params or ())
        rows = cur.fetchall()
        cur.close()
        return pd.DataFrame(rows)

    def execute(self, sql, params=None):
        cur = self.conn.cursor()
        cur.execute(sql, params or ())
        self.conn.commit()
        cur.close()

    # Insert a Result and mimic the trigger that updates Medal_Summary
    def insert_result(self, result_id, event_id, medal, athlete_id):
        cur = self.conn.cursor()
        try:
            cur.execute('INSERT INTO Result (Result_ID, Event_ID, Medal, Athlete_ID) VALUES (%s,%s,%s,%s)'
                        , (result_id, event_id, medal, athlete_id))

            # find athlete's country
            cur.execute('SELECT Country_ID FROM Athlete WHERE Athlete_ID = %s', (athlete_id,))
            r = cur.fetchone()
            if r is None or r[0] is None:
                self.conn.commit()
                cur.close()
                return False, 'Athlete or Country not found'
            country_id = r[0]

            # prepare increments
            gold_inc = 1 if medal == 'Gold' else 0
            silver_inc = 1 if medal == 'Silver' else 0
            bronze_inc = 1 if medal == 'Bronze' else 0

            # Try update
            cur.execute('SELECT Country_ID FROM Medal_Summary WHERE Country_ID = %s', (country_id,))
            exists = cur.fetchone()
            if exists:
                cur.execute('''
                    UPDATE Medal_Summary
                    SET Gold_Count = Gold_Count + %s,
                        Silver_Count = Silver_Count + %s,
                        Bronze_Count = Bronze_Count + %s,
                        Total_Count = Total_Count + 1,
                        Last_Updated = CURRENT_TIMESTAMP
                    WHERE Country_ID = %s
                ''', (gold_inc, silver_inc, bronze_inc, country_id))
            else:
                cur.execute('''
                    INSERT INTO Medal_Summary (Country_ID, Gold_Count, Silver_Count, Bronze_Count, Total_Count)
                    VALUES (%s,%s,%s,%s,%s)
                ''', (country_id, gold_inc, silver_inc, bronze_inc, 1))

            self.conn.commit()
            return True, 'Result inserted and Medal_Summary updated'
        except mysql.connector.Error as e:
            self.conn.rollback()
            return False, str(e)
        finally:
            cur.close()

    # Bulk insert athletes from CSV text; CSV format: First_Name,Last_Name,Gender,DOB(YYYY-MM-DD),Height,Weight,Country_ID
    def bulk_insert_athletes_from_csv_text(self, csv_text):
        import io
        df = pd.read_csv(io.StringIO(csv_text), header=None)
        cur = self.conn.cursor()
        try:
            # compute next id
            cur.execute('SELECT COALESCE(MAX(Athlete_ID),0)+1 FROM Athlete')
            next_id = cur.fetchone()[0]
            to_insert = []
            for idx, row in df.iterrows():
                fid = next_id + idx
                fn = str(row[0]).strip()
                ln = str(row[1]).strip() if len(row) > 1 else ''
                gender = str(row[2]).strip() if len(row) > 2 else None
                dob = str(row[3]).strip() if len(row) > 3 else None
                height = float(row[4]) if len(row) > 4 and not pd.isna(row[4]) else None
                weight = float(row[5]) if len(row) > 5 and not pd.isna(row[5]) else None
                country_id = int(row[6]) if len(row) > 6 and not pd.isna(row[6]) else None
                to_insert.append((fid, fn, None, ln, gender, dob, height, weight, country_id))

            cur.executemany('''
                INSERT INTO Athlete (Athlete_ID, First_Name, Middle_Name, Last_Name, Gender, DOB, Height, Weight, Country_ID)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            ''', to_insert)
            self.conn.commit()
            return True, f'Inserted {len(to_insert)} athletes'
        except Exception as e:
            self.conn.rollback()
            return False, str(e)
        finally:
            cur.close()

    def generate_report(self, game_year, region=''):
        sql_total = '''
            SELECT COUNT(*) AS total
            FROM Result r
            JOIN Event e ON r.Event_ID = e.Event_ID
            JOIN Olympic_Game og ON e.Game_ID = og.Game_ID
            JOIN Country c ON og.Country_ID = c.Country_ID
            WHERE og.Year = %s
        '''
        params = [game_year]
        if region:
            # filter total by host-country region (case-insensitive)
            sql_total += ' AND LOWER(c.Region) = LOWER(%s)'
            params.append(region)

        df_total = self.query_df(sql_total, tuple(params))
        total = int(df_total['total'].iloc[0]) if not df_total.empty else 0

        # Determine top country by golds. Apply the same region filter when provided
        # NOTE: region refers to the country's Region (athlete nationality) for this metric.
        sql_top = '''
            SELECT c.Name AS country_name, SUM(CASE WHEN r.Medal = 'Gold' THEN 1 ELSE 0 END) AS golds
            FROM Result r
            JOIN Athlete a ON r.Athlete_ID = a.Athlete_ID
            JOIN Country c ON a.Country_ID = c.Country_ID
            JOIN Event e ON r.Event_ID = e.Event_ID
            JOIN Olympic_Game og ON e.Game_ID = og.Game_ID
            WHERE og.Year = %s
        '''
        params_top = [game_year]
        if region:
            sql_top += ' AND LOWER(c.Region) = LOWER(%s)'
            params_top.append(region)
        sql_top += '''
            GROUP BY c.Country_ID, c.Name
            ORDER BY golds DESC
            LIMIT 1
        '''
        df_top = self.query_df(sql_top, tuple(params_top))
        top_country = df_top['country_name'].iloc[0] if not df_top.empty else ''
        gold_count = int(df_top['golds'].iloc[0]) if not df_top.empty else 0

        return dict(total_medals=total, top_country=top_country, gold_medal_count=gold_count)

    def get_medal_value(self, medal_type):
        mapping = {'Gold':3, 'Silver':2, 'Bronze':1}
        return mapping.get(medal_type, 0)

    def get_country_rank(self, country_id, game_year):
        # calculate medal value per country and rank
        sql = '''
            SELECT a.Country_ID AS country_id, SUM(
                CASE WHEN r.Medal = 'Gold' THEN 3 WHEN r.Medal = 'Silver' THEN 2 WHEN r.Medal = 'Bronze' THEN 1 ELSE 0 END
            ) AS points
            FROM Result r
            JOIN Athlete a ON r.Athlete_ID = a.Athlete_ID
            JOIN Event e ON r.Event_ID = e.Event_ID
            JOIN Olympic_Game og ON e.Game_ID = og.Game_ID
            WHERE og.Year = %s
            GROUP BY a.Country_ID
        '''
        df = self.query_df(sql, (game_year,))
        if df.empty:
            return None
        df = df.sort_values(by='points', ascending=False).reset_index(drop=True)
        df['rank'] = df.index + 1
        row = df[df['country_id'] == int(country_id)]
        if row.empty:
            return None
        return int(row['rank'].iloc[0])
