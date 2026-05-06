### ScoutIQ - Football Scouting Management System
### Follows the same pattern as the Flask Blog demo (Guide 4 - Database)
### Uses pyodbc for SQL Server instead of sqlite3, but same logic throughout

from flask import Flask, render_template, url_for, flash, redirect, request
from forms import AddPlayerForm, AddEvaluationForm, AddScoutForm, UpdatePlayerForm
import os
import pyodbc

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SCOUTIQ_SECRET_KEY', 'dev-secret-key')

# ── SQL Server connection string ──────────────────────────────────────────────
# Same concept as conn = sqlite3.connect('blog.db') in the demo
# but using pyodbc for SQL Server
CONNECTION_STRING = (
    f"DRIVER={{{os.getenv('SCOUTIQ_DB_DRIVER', 'ODBC Driver 18 for SQL Server')}}};"
    f"SERVER={os.getenv('SCOUTIQ_DB_SERVER', '')};"
    f"DATABASE={os.getenv('SCOUTIQ_DB_NAME', '')};"
    f"UID={os.getenv('SCOUTIQ_DB_USER', '')};"
    f"PWD={os.getenv('SCOUTIQ_DB_PASSWORD', '')};"
    'TrustServerCertificate=yes;'
)

def get_conn():
    """Returns a new SQL Server connection — same role as sqlite3.connect() in the demo."""
    return pyodbc.connect(CONNECTION_STRING)


# ── dict_factory equivalent for pyodbc ───────────────────────────────────────
# In the demo: conn.row_factory = dict_factory
# pyodbc doesn't support row_factory, so we convert rows manually using this helper
def rows_to_dicts(cursor):
    """Convert pyodbc cursor rows to a list of dicts — mirrors dict_factory in the demo."""
    columns = [col[0] for col in cursor.description]
    return [dict(zip(columns, row)) for row in cursor.fetchall()]

def row_to_dict(cursor):
    """Single row version of rows_to_dicts."""
    columns = [col[0] for col in cursor.description]
    row = cursor.fetchone()
    return dict(zip(columns, row)) if row else None


# ── HOME PAGE — Query 1: JOIN ─────────────────────────────────────────────────
# Demonstrates a JOIN query across 6 tables:
# Player → Scouting_Evaluations → Scout → Contract → Professional_Contract → Team
@app.route("/")
@app.route("/home")
def home():
    conn = get_conn()       # Same as: conn = sqlite3.connect('blog.db')
    c = conn.cursor()

    # JOIN query — same SELECT as demo, just using SQL Server syntax
    c.execute("""
        SELECT
            p.PlayerName,
            p.Nationality,
            p.Position,
            p.PlayingStyle,
            se.OverallRating,
            se.PassingRating,
            se.DribblingRating,
            se.VisionRating,
            se.DefensiveRating,
            se.Strengths,
            se.Weaknesses,
            se.ReportDate,
            s.Name        AS ScoutName,
            s.Organization AS ScoutOrg,
            t.TeamName,
            t.League,
            pc.Salary
        FROM Player p
        JOIN Scouting_Evaluations se       ON p.PlayerID    = se.PlayerID
        JOIN Scout s                       ON se.Scout_ID   = s.Scout_ID
        LEFT JOIN Contract c               ON p.PlayerID    = c.PlayerID
        LEFT JOIN Professional_Contract pc ON c.Contract_ID = pc.Contract_ID
        LEFT JOIN Team t                   ON pc.Team_ID    = t.Team_ID
        ORDER BY se.OverallRating DESC
    """)
    evaluations = rows_to_dicts(c)  # Same role as c.fetchall() in the demo
    conn.close()
    return render_template('home.html', evaluations=evaluations)


# ── ADD PLAYER — mirrors register() in the demo ───────────────────────────────
@app.route("/add_player", methods=['GET', 'POST'])
def add_player():
    form = AddPlayerForm()

    if form.validate_on_submit():
        conn = get_conn()
        c = conn.cursor()

        # Same pattern as demo: build query, execute, commit
        query = '''INSERT INTO Player (PlayerName, Nationality, Position, PlayingStyle, DateOfBirth)
                   VALUES (?, ?, ?, ?, ?)'''
        c.execute(query, (
            form.player_name.data,
            form.nationality.data,
            form.position.data,
            form.playing_style.data,
            form.date_of_birth.data
        ))
        conn.commit()   # Commit the changes — same as demo
        conn.close()

        flash(f'Player {form.player_name.data} added successfully!', 'success')
        return redirect(url_for('home'))

    return render_template('add_player.html', title='Add Player', form=form)


# ── ADD EVALUATION — mirrors blog() in the demo ───────────────────────────────
@app.route("/add_evaluation", methods=['GET', 'POST'])
def add_evaluation():
    conn = get_conn()
    c = conn.cursor()

    # Load player names for the dropdown — same pattern as loading usernames in the demo
    c.execute("SELECT PlayerID, PlayerName FROM Player ORDER BY PlayerName")
    player_rows = c.fetchall()
    players = [(i, row[1]) for i, row in enumerate(player_rows)]
    player_ids = [row[0] for row in player_rows]

    # Load scout names for the dropdown
    c.execute("SELECT Scout_ID, Name FROM Scout ORDER BY Name")
    scout_rows = c.fetchall()
    scouts = [(i, row[1]) for i, row in enumerate(scout_rows)]
    scout_ids = [row[0] for row in scout_rows]

    conn.close()

    form = AddEvaluationForm()
    form.player_name.choices = players
    form.scout_name.choices  = scouts

    if form.validate_on_submit():
        conn2 = get_conn()
        c2 = conn2.cursor()

        # Resolve index → actual DB ID
        actual_player_id = player_ids[form.player_name.data]
        actual_scout_id  = scout_ids[form.scout_name.data]

        # Insert the new evaluation — same insert pattern as the demo
        query = '''INSERT INTO Scouting_Evaluations
                   (ReportDate, OverallRating, PassingRating, DribblingRating,
                    VisionRating, DefensiveRating, Strengths, Weaknesses, PlayerID, Scout_ID)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)'''
        c2.execute(query, (
            form.report_date.data,
            form.overall_rating.data,
            form.passing_rating.data,
            form.dribbling_rating.data,
            form.vision_rating.data,
            form.defensive_rating.data,
            form.strengths.data,
            form.weaknesses.data,
            actual_player_id,
            actual_scout_id
        ))
        conn2.commit()  # Commit the changes — same as demo
        conn2.close()

        flash('Scouting evaluation submitted successfully!', 'success')
        return redirect(url_for('home'))

    return render_template('add_evaluation.html', title='Add Evaluation', form=form)


# ── ADD SCOUT ──────────────────────────────────────────────────────────────────
@app.route("/add_scout", methods=['GET', 'POST'])
def add_scout():
    form = AddScoutForm()

    if form.validate_on_submit():
        conn = get_conn()
        c = conn.cursor()
        query = 'INSERT INTO Scout (Name, Email, Organization, ExperienceYears) VALUES (?, ?, ?, ?)'
        c.execute(query, (
            form.name.data,
            form.email.data,
            form.organization.data,
            form.experience_years.data
        ))
        conn.commit()
        conn.close()
        flash(f'Scout {form.name.data} added!', 'success')
        return redirect(url_for('home'))

    return render_template('add_scout.html', title='Add Scout', form=form)


# ── QUERY 2: DIVISION ─────────────────────────────────────────────────────────
# Relational division — players evaluated by EVERY scout in the system
@app.route("/division")
def division():
    conn = get_conn()
    c = conn.cursor()

    c.execute("SELECT COUNT(*) AS total FROM Scout")
    scout_count = c.fetchone()[0]

    # Double NOT EXISTS — relational division (same SQL works in SQL Server)
    c.execute("""
        SELECT p.PlayerID, p.PlayerName, p.Position, p.Nationality
        FROM Player p
        WHERE NOT EXISTS (
            SELECT s.Scout_ID
            FROM Scout s
            WHERE NOT EXISTS (
                SELECT se.Report_ID
                FROM Scouting_Evaluations se
                WHERE se.PlayerID = p.PlayerID
                  AND se.Scout_ID = s.Scout_ID
            )
        )
    """)
    players = rows_to_dicts(c)
    conn.close()
    return render_template('division.html', players=players, scout_count=scout_count)


# ── QUERY 3: AGGREGATION ──────────────────────────────────────────────────────
# System-wide stats using COUNT, AVG, MIN, MAX, SUM
@app.route("/stats")
def stats():
    conn = get_conn()
    c = conn.cursor()

    # SQL Server uses ROUND(AVG(CAST(...AS FLOAT)),1) for decimal averages
    c.execute("""
        SELECT
            (SELECT COUNT(*)                                   FROM Player)               AS TotalPlayers,
            (SELECT COUNT(*)                                   FROM Scout)                AS TotalScouts,
            (SELECT COUNT(*)                                   FROM Scouting_Evaluations) AS TotalReports,
            (SELECT ROUND(AVG(CAST(OverallRating AS FLOAT)),1) FROM Scouting_Evaluations) AS AvgOverallRating,
            (SELECT MAX(OverallRating)                         FROM Scouting_Evaluations) AS MaxOverallRating,
            (SELECT MIN(OverallRating)                         FROM Scouting_Evaluations) AS MinOverallRating,
            (SELECT COUNT(*)                                   FROM Contract)             AS TotalContracts,
            (SELECT ROUND(SUM(TotalValue)/1000000.0, 2)        FROM Contract)            AS TotalContractValueM,
            (SELECT ROUND(AVG(TotalValue)/1000000.0, 2)        FROM Contract)            AS AvgContractValueM,
            (SELECT MAX(TotalValue)                            FROM Contract)             AS MaxContractValue,
            (SELECT MIN(TotalValue)                            FROM Contract)             AS MinContractValue,
            (SELECT MAX(ExperienceYears)                       FROM Scout)                AS MaxScoutExperience
    """)
    stats_data = row_to_dict(c)
    conn.close()
    return render_template('stats.html', stats=stats_data)


# ── QUERY 4: AGGREGATION WITH GROUP BY ───────────────────────────────────────
@app.route("/groupby")
def groupby():
    conn = get_conn()
    c = conn.cursor()
    group_type = request.args.get('type', 'position')

    if group_type == 'nationality':
        # SQL Server uses STRING_AGG instead of GROUP_CONCAT
        c.execute("""
            SELECT
                p.Nationality                                                         AS GroupLabel,
                COUNT(DISTINCT p.PlayerID)                                           AS PlayerCount,
                ROUND(AVG(CAST(se.OverallRating AS FLOAT)), 1)                      AS AvgOverall,
                MAX(se.OverallRating)                                                AS BestRating,
                STRING_AGG(p.PlayerName, ', ') WITHIN GROUP (ORDER BY p.PlayerName) AS Players
            FROM Player p
            LEFT JOIN Scouting_Evaluations se ON p.PlayerID = se.PlayerID
            GROUP BY p.Nationality
            ORDER BY PlayerCount DESC, AvgOverall DESC
        """)
    elif group_type == 'league':
        c.execute("""
            SELECT
                t.TeamName                                    AS GroupLabel,
                t.League,
                COUNT(DISTINCT p.PlayerID)                   AS PlayerCount,
                ROUND(SUM(pc.Salary) / 1000000.0, 2)        AS TotalSalaryM,
                ROUND(AVG(pc.Salary) / 1000000.0, 2)        AS AvgSalaryM,
                MAX(pc.Salary)                               AS MaxSalary
            FROM Team t
            LEFT JOIN Professional_Contract pc ON t.Team_ID      = pc.Team_ID
            LEFT JOIN Contract c               ON pc.Contract_ID  = c.Contract_ID
            LEFT JOIN Player p                 ON c.PlayerID      = p.PlayerID
            GROUP BY t.Team_ID, t.TeamName, t.League
            ORDER BY TotalSalaryM DESC
        """)
    else:  # position (default)
        c.execute("""
            SELECT
                p.Position                                       AS GroupLabel,
                COUNT(DISTINCT p.PlayerID)                      AS PlayerCount,
                ROUND(AVG(CAST(se.OverallRating   AS FLOAT)),1) AS AvgOverall,
                ROUND(AVG(CAST(se.PassingRating   AS FLOAT)),1) AS AvgPassing,
                ROUND(AVG(CAST(se.DribblingRating AS FLOAT)),1) AS AvgDribbling,
                ROUND(AVG(CAST(se.VisionRating    AS FLOAT)),1) AS AvgVision,
                ROUND(AVG(CAST(se.DefensiveRating AS FLOAT)),1) AS AvgDefensive,
                MAX(se.OverallRating)                           AS BestRating
            FROM Player p
            LEFT JOIN Scouting_Evaluations se ON p.PlayerID = se.PlayerID
            GROUP BY p.Position
            ORDER BY AvgOverall DESC
        """)

    results = rows_to_dicts(c)
    conn.close()
    return render_template('groupby.html', results=results, group_type=group_type)


# ── QUERY 5: UPDATE ───────────────────────────────────────────────────────────
@app.route("/update", methods=['GET', 'POST'])
def update():
    conn = get_conn()
    c = conn.cursor()

    c.execute("SELECT PlayerID, PlayerName, Position, PlayingStyle FROM Player ORDER BY PlayerName")
    players = rows_to_dicts(c)

    c.execute("""
        SELECT pc.Contract_ID, p.PlayerName, pc.Salary, t.TeamName
        FROM Professional_Contract pc
        JOIN Contract c ON pc.Contract_ID = c.Contract_ID
        JOIN Player p   ON c.PlayerID     = p.PlayerID
        JOIN Team t     ON pc.Team_ID     = t.Team_ID
    """)
    contracts = rows_to_dicts(c)
    conn.close()

    if request.method == 'POST':
        action = request.form.get('action')

        if action == 'update_player':
            player_id     = request.form.get('player_id')
            position      = request.form.get('position')
            playing_style = request.form.get('playing_style')

            conn2 = get_conn()
            c2 = conn2.cursor()
            # UPDATE query — same pattern as demo
            query = 'UPDATE Player SET Position = ?, PlayingStyle = ? WHERE PlayerID = ?'
            c2.execute(query, (position, playing_style, player_id))
            conn2.commit()
            conn2.close()
            flash('Player updated successfully!', 'success')
            return redirect(url_for('update'))

        elif action == 'update_salary':
            contract_id = request.form.get('contract_id')
            new_salary  = float(request.form.get('new_salary'))

            conn2 = get_conn()
            c2 = conn2.cursor()

            # Check current salary before updating (Trigger #2 will also enforce this at DB level)
            c2.execute('SELECT Salary FROM Professional_Contract WHERE Contract_ID = ?', (contract_id,))
            row = c2.fetchone()
            if row and new_salary < float(row[0]) * 0.5:
                flash('Update rejected: Salary cannot be cut by more than 50% in one update (Trigger #2 assertion).', 'danger')
                conn2.close()
                return redirect(url_for('update'))

            query = 'UPDATE Professional_Contract SET Salary = ? WHERE Contract_ID = ?'
            c2.execute(query, (new_salary, contract_id))
            conn2.commit()
            conn2.close()
            flash('Salary updated! Trigger #3 logged this change to AuditLog.', 'success')
            return redirect(url_for('update'))

    return render_template('update.html', players=players, contracts=contracts)


# ── QUERY 6: DELETE WITH CASCADE ─────────────────────────────────────────────
@app.route("/delete", methods=['GET', 'POST'])
def delete():
    conn = get_conn()
    c = conn.cursor()
    c.execute("SELECT PlayerID, PlayerName, Position, Nationality FROM Player ORDER BY PlayerName")
    players = rows_to_dicts(c)
    conn.close()

    preview = None
    selected_player = None

    if request.method == 'POST':
        action    = request.form.get('action')
        player_id = request.form.get('player_id')

        if action == 'preview':
            conn2 = get_conn()
            c2 = conn2.cursor()

            c2.execute("SELECT * FROM Player WHERE PlayerID = ?", (player_id,))
            selected_player = row_to_dict(c2)

            c2.execute("SELECT COUNT(*) FROM Performance WHERE PlayerID = ?", (player_id,))
            perf = c2.fetchone()[0]

            c2.execute("SELECT COUNT(*) FROM Scouting_Evaluations WHERE PlayerID = ?", (player_id,))
            evals = c2.fetchone()[0]

            c2.execute("SELECT Contract_ID FROM Contract WHERE PlayerID = ?", (player_id,))
            contract_ids = [r[0] for r in c2.fetchall()]

            prof = end_ = 0
            if contract_ids:
                ph = ','.join('?' * len(contract_ids))
                c2.execute(f"SELECT COUNT(*) FROM Professional_Contract WHERE Contract_ID IN ({ph})", contract_ids)
                prof = c2.fetchone()[0]
                c2.execute(f"SELECT COUNT(*) FROM Endorsement_Deal WHERE Contract_ID IN ({ph})", contract_ids)
                end_ = c2.fetchone()[0]

            conn2.close()
            preview = {
                'performances':           perf,
                'evaluations':            evals,
                'contracts':              len(contract_ids),
                'professional_contracts': prof,
                'endorsement_deals':      end_
            }

        elif action == 'confirm_delete':
            conn2 = get_conn()
            c2 = conn2.cursor()

            c2.execute("SELECT PlayerName FROM Player WHERE PlayerID = ?", (player_id,))
            row = c2.fetchone()
            name = row[0] if row else 'Unknown'

            # Single DELETE — Trigger #1 fires, then CASCADE removes all child rows
            query = 'DELETE FROM Player WHERE PlayerID = ?'
            c2.execute(query, (player_id,))
            conn2.commit()
            conn2.close()

            flash(f'{name} deleted. All related records removed by CASCADE. Trigger #1 logged the deletion.', 'success')
            return redirect(url_for('delete'))

    return render_template('delete.html', players=players,
                           preview=preview, selected_player=selected_player)


# ── CUSTOM SQL QUERY ──────────────────────────────────────────────────────────
@app.route("/custom_query", methods=['GET', 'POST'])
def custom_query():
    results   = None
    columns   = []
    error     = None
    sql_input = None

    if request.method == 'POST':
        sql_input = request.form.get('sql_input', '').strip()

        # Only allow SELECT queries — block anything destructive
        first_word = sql_input.upper().split()[0] if sql_input else ''
        if first_word not in ('SELECT', 'WITH'):
            error = 'Only SELECT queries are permitted in the custom query panel.'
        else:
            try:
                conn = get_conn()
                c = conn.cursor()
                c.execute(sql_input)
                columns = [col[0] for col in c.description]
                rows    = c.fetchall()
                # Convert to list of dicts so template can access by column name
                results = [dict(zip(columns, row)) for row in rows]
                conn.close()
            except Exception as e:
                error = str(e)

    return render_template('custom_query.html',
                           results=results, columns=columns,
                           error=error, sql_input=sql_input)


# ── AUDIT LOG ─────────────────────────────────────────────────────────────────
@app.route("/audit")
def audit():
    conn = get_conn()
    c = conn.cursor()
    # SQL Server uses TOP instead of LIMIT
    c.execute("SELECT TOP 50 * FROM AuditLog ORDER BY LogID DESC")
    logs = rows_to_dicts(c)
    conn.close()
    return render_template('audit.html', logs=logs)


# ── TRIGGERS INFO ─────────────────────────────────────────────────────────────
@app.route("/triggers")
def triggers():
    conn = get_conn()
    c = conn.cursor()
    # Query trigger definitions from SQL Server system catalog
    c.execute("""
        SELECT
            t.name,
            OBJECT_NAME(t.parent_id) AS tbl_name,
            OBJECT_DEFINITION(t.object_id) AS sql
        FROM sys.triggers t
        WHERE t.is_ms_shipped = 0
          AND t.parent_class = 1
        ORDER BY t.name
    """)
    trigger_list = rows_to_dicts(c)
    conn.close()
    return render_template('triggers.html', triggers=trigger_list)


if __name__ == '__main__':
    app.run(debug=True)
