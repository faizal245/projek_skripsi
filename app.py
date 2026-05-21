from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import sqlite3
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import os
import json

app = Flask(__name__)
app.secret_key = 'boneka_thrifting_secret_key_2024'
app.config['UPLOAD_FOLDER'] = 'static/uploads/'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

# Buat folder uploads jika belum ada
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Database connection helper
def get_db():
    conn = sqlite3.connect('database.db')
    conn.row_factory = sqlite3.Row
    return conn

# Initialize database
def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # Tabel users
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    
    # Tabel boneka
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS boneka (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_boneka TEXT UNIQUE NOT NULL,
            nama_boneka TEXT NOT NULL,
            kategori TEXT NOT NULL,
            harga INTEGER NOT NULL,
            stok INTEGER NOT NULL,
            gambar TEXT,
            tanggal_masuk TEXT NOT NULL
        )
    ''')
    
    # Tabel penjualan
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS penjualan (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kode_boneka TEXT NOT NULL,
            nama_boneka TEXT NOT NULL,
            jumlah INTEGER NOT NULL,
            harga INTEGER NOT NULL,
            total INTEGER NOT NULL,
            tanggal TEXT NOT NULL
        )
    ''')
    
    # Insert default user if not exists
    cursor.execute('SELECT * FROM users WHERE username = ?', ('admin',))
    if not cursor.fetchone():
        cursor.execute('INSERT INTO users (username, password) VALUES (?, ?)',
                      ('admin', generate_password_hash('admin123')))
    
    conn.commit()
    conn.close()

# Check allowed file extension
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Login required decorator
def login_required(f):
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    wrapper.__name__ = f.__name__
    return wrapper

# Routes
@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = get_db()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error='Username atau password salah!')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    conn = get_db()
    
    # Total stok
    total_stok = conn.execute('SELECT SUM(stok) as total FROM boneka').fetchone()['total'] or 0
    
    # Total penjualan
    total_penjualan = conn.execute('SELECT SUM(jumlah) as total FROM penjualan').fetchone()['total'] or 0
    
    # Barang terlaris
    terlaris = conn.execute('''
        SELECT nama_boneka, SUM(jumlah) as total_terjual 
        FROM penjualan 
        GROUP BY nama_boneka 
        ORDER BY total_terjual DESC 
        LIMIT 1
    ''').fetchone()
    
    # Barang hampir habis (stok <= 5)
    hampir_habis = conn.execute('SELECT * FROM boneka WHERE stok <= 5 AND stok > 0').fetchall()
    
    # Data untuk grafik (6 bulan terakhir)
    raw_grafik_data = conn.execute('''
        SELECT strftime('%Y-%m', tanggal) as bulan, SUM(jumlah) as total
        FROM penjualan
        WHERE tanggal >= date('now', '-5 months')
        GROUP BY bulan
        ORDER BY bulan
    ''').fetchall()
    
    # Data stok per kategori
    raw_stok_kategori = conn.execute('''
        SELECT kategori, SUM(stok) as total_stok
        FROM boneka
        GROUP BY kategori
    ''').fetchall()
    
    conn.close()
    
    # 🌟 PERBAIKAN: Konversi data sqlite3.Row menjadi list dictionary standar Python
    grafik_data = [dict(row) for row in raw_grafik_data]
    stok_kategori = [dict(row) for row in raw_stok_kategori]
    
    return render_template('dashboard.html', 
                           total_stok=total_stok,
                           total_penjualan=total_penjualan,
                           terlaris=terlaris,
                           hampir_habis=hampir_habis,
                           grafik_data=grafik_data,
                           stok_kategori=stok_kategori)

@app.route('/boneka')
@login_required
def boneka():
    conn = get_db()
    data_boneka = conn.execute('SELECT * FROM boneka ORDER BY id DESC').fetchall()
    conn.close()
    return render_template('boneka.html', boneka=data_boneka)

@app.route('/boneka/tambah', methods=['POST'])
@login_required
def tambah_boneka():
    kode_boneka = request.form['kode_boneka']
    nama_boneka = request.form['nama_boneka']
    kategori = request.form['kategori']
    harga = request.form['harga']
    stok = request.form['stok']
    tanggal_masuk = datetime.now().strftime('%Y-%m-%d')
    
    gambar = None
    if 'gambar' in request.files:
        file = request.files['gambar']
        if file and allowed_file(file.filename):
            filename = secure_filename(f"{kode_boneka}_{file.filename}")
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            gambar = filename
    
    conn = get_db()
    try:
        conn.execute('''
            INSERT INTO boneka (kode_boneka, nama_boneka, kategori, harga, stok, gambar, tanggal_masuk)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (kode_boneka, nama_boneka, kategori, harga, stok, gambar, tanggal_masuk))
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    conn.close()
    
    return redirect(url_for('boneka'))

@app.route('/boneka/edit/<int:id>', methods=['POST'])
@login_required
def edit_boneka(id):
    nama_boneka = request.form['nama_boneka']
    kategori = request.form['kategori']
    harga = request.form['harga']
    stok = request.form['stok']
    
    conn = get_db()
    conn.execute('''
        UPDATE boneka 
        SET nama_boneka=?, kategori=?, harga=?, stok=?
        WHERE id=?
    ''', (nama_boneka, kategori, harga, stok, id))
    conn.commit()
    conn.close()
    
    return redirect(url_for('boneka'))

@app.route('/boneka/hapus/<int:id>')
@login_required
def hapus_boneka(id):
    conn = get_db()
    conn.execute('DELETE FROM boneka WHERE id=?', (id,))
    conn.commit()
    conn.close()
    return redirect(url_for('boneka'))

@app.route('/penjualan')
@login_required
def penjualan():
    conn = get_db()
    data_penjualan = conn.execute('SELECT * FROM penjualan ORDER BY id DESC LIMIT 50').fetchall()
    data_boneka = conn.execute('SELECT * FROM boneka WHERE stok > 0 ORDER BY nama_boneka').fetchall()
    conn.close()
    return render_template('penjualan.html', penjualan=data_penjualan, boneka=data_boneka)

@app.route('/penjualan/tambah', methods=['POST'])
@login_required
def tambah_penjualan():
    kode_boneka = request.form['kode_boneka']
    nama_boneka = request.form['nama_boneka']
    jumlah = int(request.form['jumlah'])
    harga = int(request.form['harga'])
    total = jumlah * harga
    tanggal = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    conn = get_db()
    
    # Cek stok
    boneka = conn.execute('SELECT stok FROM boneka WHERE kode_boneka=?', (kode_boneka,)).fetchone()
    if boneka and boneka['stok'] >= jumlah:
        # Kurangi stok
        conn.execute('UPDATE boneka SET stok = stok - ? WHERE kode_boneka=?', (jumlah, kode_boneka))
        
        # Tambah penjualan
        conn.execute('''
            INSERT INTO penjualan (kode_boneka, nama_boneka, jumlah, harga, total, tanggal)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (kode_boneka, nama_boneka, jumlah, harga, total, tanggal))
        conn.commit()
    else:
        return 'Stok tidak mencukupi!', 400
    
    conn.close()
    return redirect(url_for('penjualan'))

@app.route('/prediksi')
@login_required
def prediksi():
    conn = get_db()
    
    # Ambil data penjualan per bulan untuk 3 bulan terakhir
    data_prediksi = conn.execute('''
        SELECT 
            strftime('%Y-%m', tanggal) as bulan,
            SUM(jumlah) as total_penjualan
        FROM penjualan
        GROUP BY bulan
        ORDER BY bulan DESC
        LIMIT 3
    ''').fetchall()
    
    prediksi = None
    if len(data_prediksi) >= 3:
        # Hitung moving average dari 3 bulan terakhir
        total = sum(item['total_penjualan'] for item in data_prediksi)
        prediksi = round(total / 3, 2)
    
    # Data untuk grafik
    raw_grafik_bulanan = conn.execute('''
        SELECT 
            strftime('%Y-%m', tanggal) as bulan,
            SUM(jumlah) as total_penjualan
        FROM penjualan
        GROUP BY bulan
        ORDER BY bulan
        LIMIT 6
    ''').fetchall()
    
    # Semua data penjualan untuk tabel
    riwayat = conn.execute('SELECT * FROM penjualan ORDER BY tanggal DESC LIMIT 20').fetchall()
    
    conn.close()
    
    # 🌟 PERBAIKAN: Konversi grafik_bulanan menjadi list dictionary agar tidak memicu error JSON di prediksi.html
    grafik_bulanan = [dict(row) for row in raw_grafik_bulanan]
    
    return render_template('prediksi.html', 
                           prediksi=prediksi, 
                           grafik_bulanan=grafik_bulanan,
                           riwayat=riwayat,
                           data_prediksi=data_prediksi)

@app.route('/api/grafik-data')
@login_required
def api_grafik_data():
    conn = get_db()
    penjualan = conn.execute('''
        SELECT strftime('%Y-%m', tanggal) as bulan, SUM(jumlah) as total
        FROM penjualan
        GROUP BY bulan
        ORDER BY bulan
    ''').fetchall()
    conn.close()
    return jsonify([dict(row) for row in penjualan])

# Jalankan aplikasi
# if __name__ == '__main__':
#     init_db()
#     app.run(debug=True, host='127.0.0.1', port=5000)

if __name__ == '__main__':
    app.run(debug=True)