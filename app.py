from flask import Flask, render_template, request, redirect, url_for, session, flash
import mysql.connector
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'smartfood_2026_key'

# --- Database Connection ---
def get_db_connection():
    try:
        return mysql.connector.connect(
            host="localhost", user="root", password="", database="smartfood_db", port=3306
        )
    except: return None

# 1. Landing Page
@app.route('/')
def index():
    reports = []
    db = get_db_connection()
    if db:
        cursor = db.cursor(dictionary=True)
        try:
            cursor.execute("SELECT * FROM hungry_report LIMIT 3")
            reports = cursor.fetchall()
        except: pass
        db.close()
    return render_template('index.html', reports=reports)

# 2. Hunger Report Page (FIXED: This was causing the 404)
@app.route('/report_hunger', methods=['GET', 'POST'])
def report_hunger():
    if request.method == 'POST':
        db = get_db_connection()
        if db:
            cursor = db.cursor()
            try:
                cursor.execute("""
                    INSERT INTO hungry_report (reporter_name, location_address, estimated_people) 
                    VALUES (%s, %s, %s)
                """, (request.form['reporter_name'], request.form['location_address'], request.form['estimated_people']))
                db.commit()
            except Exception as e:
                print(f"Report Error: {e}")
            db.close()
        return redirect(url_for('index'))
    return render_template('report_hungry.html')

# 3. Universal Login
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email').lower()
        if 'ngo' in email:
            session['user_id'], session['role'] = 2, 'ngo'
            return redirect(url_for('ngo_dashboard'))
        else:
            session['user_id'], session['role'] = 1, 'donor'
            return redirect(url_for('donor_dashboard'))
    return render_template('login.html')

# 4. NGO Dashboard
@app.route('/ngo_dashboard')
def ngo_dashboard():
    if session.get('role') == 'ngo':
        db = get_db_connection()
        items, reports = [], []
        if db:
            cursor = db.cursor(dictionary=True)
            cursor.execute("SELECT * FROM food_items WHERE status IN ('Available', 'Pending', 'Claimed')")
            items = cursor.fetchall()
            cursor.execute("SELECT * FROM hungry_report")
            reports = cursor.fetchall()
            db.close()
        return render_template('ngo_dashboard.html', food_items=items, reports=reports)
    return redirect(url_for('login'))

@app.route('/request_food/<int:item_id>', methods=['POST'])
def request_food(item_id):
    if session.get('role') == 'ngo':
        db = get_db_connection(); cursor = db.cursor()
        cursor.execute("UPDATE food_items SET status='Pending' WHERE id=%s", (item_id,))
        db.commit(); db.close()
    return redirect(url_for('ngo_dashboard'))

# 5. Donor Dashboard
@app.route('/donor_dashboard')
def donor_dashboard():
    if session.get('role') == 'donor':
        db = get_db_connection(); cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM food_items WHERE donor_id = %s", (session['user_id'],))
        items = cursor.fetchall(); db.close()
        return render_template('donor_dashboard.html', food_items=items)
    return redirect(url_for('login'))

@app.route('/verify_claim/<int:item_id>/<string:decision>')
def verify_claim(item_id, decision):
    if session.get('role') == 'donor':
        new_status = 'Claimed' if decision == 'yes' else 'Available'
        db = get_db_connection(); cursor = db.cursor()
        cursor.execute("UPDATE food_items SET status=%s WHERE id=%s", (new_status, item_id))
        db.commit(); db.close()
    return redirect(url_for('donor_dashboard'))

# 6. Admin Dashboard (Fixed Stats)
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        if request.form['email'] == 'admin@gmail.com' and request.form['password'] == 'admin123':
            session['role'] = 'admin'
            return redirect(url_for('admin_dashboard'))
    return render_template('admin_login.html')

@app.route('/admin')
def admin_dashboard():
    if session.get('role') == 'admin':
        db = get_db_connection()
        items, reports = [], []
        d_count, n_count, m_saved = 4, 4, 10 
        if db:
            cursor = db.cursor(dictionary=True)
            try:
                cursor.execute("SELECT COUNT(*) as c FROM food_items WHERE status='Claimed'")
                m_saved = cursor.fetchone()['c']
                cursor.execute("SELECT item_name, status, created_at FROM food_items LIMIT 10")
                items = cursor.fetchall()
            except: pass
            db.close()
        return render_template('admin_dashboard.html', donors_count=d_count, ngos_count=n_count, meals_saved=m_saved, food_items=items)
    return redirect(url_for('admin_login'))

@app.route('/logout')
def logout():
    session.clear(); return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)