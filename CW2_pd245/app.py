from flask import Flask, render_template, request, redirect, url_for, make_response, session, jsonify
import sqlite3
import bcrypt

app = Flask(__name__)
app.secret_key = 'your_secret_key' 

@app.route('/')
def home():
    return render_template('home.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        email = request.form['email']
        full_name = request.form['full_name']
        date_of_birth = request.form['date_of_birth']
        password = request.form['password']
        bio_id = request.form['bio_id']

        conn = sqlite3.connect('slpp.db')
        cursor = conn.cursor()
        cursor.execute('SELECT * FROM valid_bio_ids WHERE bio_id = ?', (bio_id,))
        valid_bio_id = cursor.fetchone()
        
        if not valid_bio_id:
            conn.close()
            return "Error: Invalid BioID!"

        cursor.execute('SELECT * FROM users WHERE bio_id = ?', (bio_id,))
        existing_user = cursor.fetchone()
        
        if existing_user:
            conn.close()
            return "Error: BioID has already been used by another user!"

        cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
        existing_email = cursor.fetchone()

        if existing_email:
            conn.close()
            return "Error: Email address is already associated with an existing registered petitioner!"

        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

        try:

            cursor.execute(''' 
                INSERT INTO users (email, full_name, date_of_birth, password, bio_id)
                VALUES (?, ?, ?, ?, ?)
            ''', (email, full_name, date_of_birth, hashed_password, bio_id))
            conn.commit()
            conn.close()
            return redirect(url_for('home'))
        except sqlite3.IntegrityError:
            conn.close()
            return "Error: Email or BioID already exists!"

    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user_type = request.form['user_type']
        email = request.form['email']
        password = request.form['password']

        if user_type == 'admin':
            if email == 'admin@petition.parliament.sr' and password == '2025%shangrila':
                session.clear()
                session['is_admin'] = True
                return redirect(url_for('admin_dashboard'))
        
        elif user_type == 'petitioner':
            conn = sqlite3.connect('slpp.db')
            cursor = conn.cursor()
            cursor.execute('SELECT * FROM users WHERE email = ?', (email,))
            user = cursor.fetchone()
            conn.close()

            if user and bcrypt.checkpw(password.encode('utf-8'), user[4]):
                session.clear()
                session['user_id'] = user[0]
                session['user_name'] = user[2]
                return redirect(url_for('dashboard'))
        
        return "Invalid credentials!"

    last_username = request.cookies.get('last_username', '')
    return render_template('login.html', last_username=last_username)

@app.route('/dashboard', methods=['GET', 'POST'])
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    with sqlite3.connect('slpp.db', timeout=10) as conn:
        cursor = conn.cursor()

        if request.method == 'POST':
            title = request.form['title']
            content = request.form['content']
            user_id = session['user_id']

            try:
                cursor.execute(''' 
                    INSERT INTO petitions (title, content, created_by)
                    VALUES (?, ?, ?)
                ''', (title, content, user_id))
                conn.commit()
            except sqlite3.IntegrityError:
                conn.close()
                return "Error: A petition with this title already exists!"

        page = int(request.args.get('page', 1))
        per_page = 5
        offset = (page - 1) * per_page

        cursor.execute(''' 
            SELECT p.id, p.title, p.content, p.status, u.email, COUNT(s.id) AS signatures
            FROM petitions p
            LEFT JOIN users u ON p.created_by = u.id
            LEFT JOIN signatures s ON p.id = s.petition_id
            GROUP BY p.id
            LIMIT ? OFFSET ?
        ''', (per_page, offset))
        petitions = cursor.fetchall()

        cursor.execute('SELECT COUNT(*) FROM petitions')
        total_petitions = cursor.fetchone()[0]

    total_pages = (total_petitions + per_page - 1) // per_page

    return render_template('dashboard.html', petitions=petitions, user_name=session['user_name'], page=page, total_pages=total_pages)

@app.route('/api/petitions', methods=['GET'])
def api_get_all_petitions():
    status = request.args.get('status')

    with sqlite3.connect('slpp.db', timeout=10) as conn:
        cursor = conn.cursor()

        if status:
            cursor.execute(''' 
                SELECT id, title, content, status, created_by, COUNT(s.id) AS signatures
                FROM petitions p
                LEFT JOIN signatures s ON p.id = s.petition_id
                WHERE status = ?
                GROUP BY p.id
            ''', (status,))
        else:
            cursor.execute(''' 
                SELECT id, title, content, status, created_by, COUNT(s.id) AS signatures
                FROM petitions p
                LEFT JOIN signatures s ON p.id = s.petition_id
                GROUP BY p.id
            ''')

        petitions = cursor.fetchall()

    petitions_list = [
        {
            "petition_id": petition[0],
            "petition_title": petition[1],
            "petition_text": petition[2],
            "status": petition[3],
            "petitioner": petition[4],
            "signatures": petition[5]
        }
        for petition in petitions
    ]

    return jsonify({"petitions": petitions_list})

@app.route('/api/petitions', methods=['POST'])
def api_create_petition():
    data = request.json

    title = data.get('title')
    content = data.get('content')
    created_by = data.get('created_by')

    if not title or not content or not created_by:
        return jsonify({"error": "Missing required fields"}), 400

    with sqlite3.connect('slpp.db', timeout=10) as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(''' 
                INSERT INTO petitions (title, content, created_by)
                VALUES (?, ?, ?)
            ''', (title, content, created_by))
            conn.commit()
        except sqlite3.IntegrityError as e:
            return jsonify({"error": f"Database error: {e}"}), 500

    return jsonify({"message": "Petition created successfully"}), 201

@app.route('/sign/<int:petition_id>', methods=['POST'])
def sign_petition(petition_id):
    if 'user_id' not in session:
        return jsonify({"error": "User not logged in"}), 401

    user_id = session['user_id']

    with sqlite3.connect('slpp.db', timeout=10) as conn:
        cursor = conn.cursor()

        cursor.execute(''' 
            SELECT * FROM signatures WHERE petition_id = ? AND user_id = ?
        ''', (petition_id, user_id))
        existing_signature = cursor.fetchone()

        if existing_signature:
            return jsonify({"error": "You have already signed this petition."}), 400

        try:
            cursor.execute(''' 
                INSERT INTO signatures (petition_id, user_id)
                VALUES (?, ?)
            ''', (petition_id, user_id))
            conn.commit()
        except sqlite3.IntegrityError:
            return jsonify({"error": "Could not sign the petition. Please try again."}), 500

    return redirect(url_for('dashboard'))  

@app.route('/logout')
def logout():
    session.clear()
    response = make_response(redirect(url_for('home')))
    response.delete_cookie('last_username')
    return response

@app.route('/admin-dashboard', methods=['GET', 'POST'])
def admin_dashboard():
    if 'is_admin' not in session:
        return redirect(url_for('admin_login'))

    with sqlite3.connect('slpp.db', timeout=10) as conn:
        cursor = conn.cursor()

        if request.method == 'POST' and 'threshold' in request.form:
            threshold = int(request.form['threshold'])
            session['threshold'] = threshold

        cursor.execute(''' 
            SELECT p.id, p.title, p.content, p.status, p.threshold, COUNT(s.id) AS signatures
            FROM petitions p
            LEFT JOIN signatures s ON p.id = s.petition_id
            GROUP BY p.id
        ''')
        petitions = cursor.fetchall()

    threshold = session.get('threshold', 100)

    return render_template('admin_dashboard.html', petitions=petitions, threshold=threshold)

@app.route('/close-petition/<int:petition_id>', methods=['POST'])
def close_petition(petition_id):
    if 'is_admin' not in session:
        return redirect(url_for('admin_login'))

    response_text = request.form['response']

    with sqlite3.connect('slpp.db', timeout=10) as conn:
        cursor = conn.cursor()

        cursor.execute(''' 
            SELECT COUNT(s.id) AS signature_count, p.threshold
            FROM petitions p
            LEFT JOIN signatures s ON p.id = s.petition_id
            WHERE p.id = ?
        ''', (petition_id,))
        result = cursor.fetchone()

        if not result:
            return "Error: Petition not found!"

        signature_count, threshold = result

        if signature_count < threshold:
            return "Error: Cannot close petition. Signatures below threshold!"

        cursor.execute(''' 
            INSERT INTO petition_responses (petition_id, admin_response)
            VALUES (?, ?)
        ''', (petition_id, response_text))
        conn.commit()

        cursor.execute(''' 
            UPDATE petitions
            SET status = 'closed'
            WHERE id = ?
        ''', (petition_id,))
        conn.commit()

    return redirect(url_for('admin_dashboard'))

if __name__ == '__main__':
    app.run(debug=True)
