import os
import json
import pymysql
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from functools import wraps

app = Flask(__name__)
app.secret_key = 'super_secret_key_sae23'

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

def get_db_connection():
    return pymysql.connect(
        host=os.environ.get('DB_HOST', 'localhost'),
        user=os.environ.get('DB_USER', 'root'),
        password=os.environ.get('DB_PASSWORD', 'rootpassword'),
        database=os.environ.get('DB_NAME', 'physique_architect'),
        cursorclass=pymysql.cursors.DictCursor
    )

class User(UserMixin):
    def __init__(self, id, username, role):
        self.id = id
        self.username = username
        self.role = role

@login_manager.user_loader
def load_user(user_id):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        user_data = cursor.fetchone()
    conn.close()
    if user_data:
        return User(id=user_data['id'], username=user_data['username'], role=user_data['role'])
    return None

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or current_user.role != 'admin':
            flash("Accès refusé. Vous devez être administrateur.", "danger")
            return redirect(url_for('index'))
        return f(*args, **kwargs)
    return decorated_function

@app.route('/')
def index():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
            user_data = cursor.fetchone()
        conn.close()
        
        if user_data and check_password_hash(user_data['password_hash'], password):
            user = User(id=user_data['id'], username=user_data['username'], role=user_data['role'])
            login_user(user)
            return redirect(url_for('dashboard'))
        else:
            flash('Identifiants incorrects', 'danger')
            
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        conn = get_db_connection()
        try:
            with conn.cursor() as cursor:
                cursor.execute("SELECT * FROM users WHERE username = %s", (username,))
                if cursor.fetchone():
                    flash('Ce nom d\'utilisateur existe déjà', 'danger')
                else:
                    hash_pw = generate_password_hash(password)
                    cursor.execute("INSERT INTO users (username, password_hash, role) VALUES (%s, %s, 'user')", (username, hash_pw))
                    conn.commit()
                    flash('Inscription réussie, vous pouvez vous connecter.', 'success')
                    return redirect(url_for('login'))
        finally:
            conn.close()
            
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('profile.html')

@app.route('/add_performance', methods=['GET', 'POST'])
@login_required
def add_performance():
    conn = get_db_connection()
    if request.method == 'POST':
        exercice_id = request.form.get('exercice_id')
        date_perf = request.form.get('date_perf')
        series = request.form.get('series')
        reps = request.form.get('reps')
        poids = request.form.get('poids')
        
        if exercice_id and date_perf and series and reps and poids:
            with conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO performances (user_id, exercice_id, date_perf, series, reps, poids) 
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (current_user.id, exercice_id, date_perf, series, reps, poids))
            conn.commit()
            flash('Performance ajoutée avec succès !', 'success')
            return redirect(url_for('dashboard'))
            
    with conn.cursor() as cursor:
        cursor.execute("SELECT e.id, e.nom, m.nom as muscle_nom FROM exercices e JOIN muscles m ON e.muscle_id = m.id ORDER BY m.nom, e.nom")
        exercices = cursor.fetchall()
    conn.close()
    
    return render_template('add_performance.html', exercices=exercices)

@app.route('/admin', methods=['GET'])
@admin_required
def admin_panel():
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("SELECT * FROM cycles")
        cycles = cursor.fetchall()
        cursor.execute("SELECT * FROM muscles")
        muscles = cursor.fetchall()
    conn.close()
    return render_template('admin.html', cycles=cycles, muscles=muscles)

@app.route('/admin/add_exercice', methods=['POST'])
@admin_required
def admin_add_exercice():
    nom = request.form.get('nom')
    code = request.form.get('code')
    muscle_id = request.form.get('muscle_id')
    
    conn = get_db_connection()
    with conn.cursor() as cursor:
        cursor.execute("INSERT INTO exercices (nom, code, muscle_id) VALUES (%s, %s, %s)", (nom, code, muscle_id))
    conn.commit()
    conn.close()
    flash('Exercice ajouté !', 'success')
    return redirect(url_for('admin_panel'))

@app.route('/api/stats/<muscle_code>')
@login_required
def api_stats(muscle_code):
    conn = get_db_connection()
    with conn.cursor() as cursor:
        # Trouver les exercices liés à ce muscle
        cursor.execute("SELECT id, nom FROM exercices WHERE muscle_id = (SELECT id FROM muscles WHERE code = %s LIMIT 1)", (muscle_code,))
        exercices = cursor.fetchall()
        
        data = {}
        for ex in exercices:
            cursor.execute("""
                SELECT date_perf, MAX(poids) as max_poids 
                FROM performances 
                WHERE user_id = %s AND exercice_id = %s 
                GROUP BY date_perf 
                ORDER BY date_perf ASC
            """, (current_user.id, ex['id']))
            perfs = cursor.fetchall()
            
            dates = [p['date_perf'].strftime('%Y-%m-%d') for p in perfs]
            poids = [p['max_poids'] for p in perfs]
            
            if dates:
                data[ex['nom']] = {'dates': dates, 'poids': poids}
                
    conn.close()
    return jsonify(data)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
