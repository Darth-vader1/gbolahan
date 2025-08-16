from flask import Flask, render_template, request
import pymysql

app = Flask(__name__)

# Database connection
def get_connection():
    return pymysql.connect(
        host="localhost",
        user="root",         # change if different
        password="Gbolahan258!",         # add your MySQL password if set
        database="bincomphptest",
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor
    )

# -------------------
# Homepage
# -------------------
@app.route('/')
def home():
    return render_template("home.html")

# -------------------
# Question 1: Polling Unit results
# -------------------
@app.route('/polling_unit/<int:unit_id>')
def polling_unit_results(unit_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT pu.polling_unit_name, apr.party_abbreviation, apr.party_score
        FROM announced_pu_results apr
        JOIN polling_unit pu ON apr.polling_unit_uniqueid = pu.uniqueid
        WHERE pu.polling_unit_id = %s
    """, (unit_id,))
    results = cur.fetchall()
    conn.close()
    return render_template('polling_unit.html', unit_id=unit_id, results=results)

# -------------------
# Question 2: LGA Results (summed totals)
# -------------------
@app.route('/lga_results', methods=['GET', 'POST'])
def lga_results():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT lga_id, lga_name FROM lga WHERE state_id = 25")
    lgas = cur.fetchall()
    results = None

    if request.method == 'POST':
        lga_id = request.form['lga_id']
        cur.execute("""
            SELECT apr.party_abbreviation, SUM(apr.party_score) AS total_score
            FROM announced_pu_results apr
            JOIN polling_unit pu ON apr.polling_unit_uniqueid = pu.uniqueid
            WHERE pu.lga_id = %s
            GROUP BY apr.party_abbreviation
        """, (lga_id,))
        results = cur.fetchall()

    conn.close()
    return render_template('lga_results.html', lgas=lgas, results=results)

# -------------------
# Question 3: Add Polling Unit + Results
# -------------------
@app.route('/add_polling_unit', methods=['GET', 'POST'])
def add_polling_unit():
    conn = get_connection()
    cur = conn.cursor()

    if request.method == 'POST':
        lga_id = request.form['lga_id']
        pu_name = request.form['polling_unit_name']

        # Insert polling unit
        cur.execute("INSERT INTO polling_unit (lga_id, polling_unit_name) VALUES (%s, %s)", (lga_id, pu_name))
        new_pu_id = cur.lastrowid

        # Insert party results
        parties = ["PDP", "DPP", "ACN", "PPA", "CDC", "JP", "ANPP", "LABO", "CPP"]
        for party in parties:
            score = request.form.get(party, 0)
            cur.execute("""
                INSERT INTO announced_pu_results 
                (polling_unit_uniqueid, party_abbreviation, party_score, entered_by_user, date_entered, user_ip_address)
                VALUES (%s, %s, %s, %s, NOW(), '127.0.0.1')
            """, (new_pu_id, party, score, "admin"))

        conn.commit()
        conn.close()
        return "✅ Polling unit and results added successfully!"

    # Load LGAs
    cur.execute("SELECT lga_id, lga_name FROM lga WHERE state_id = 25")
    lgas = cur.fetchall()
    conn.close()
    return render_template('add_polling_unit.html', lgas=lgas)

if __name__ == '__main__':
    app.run(debug=True)
