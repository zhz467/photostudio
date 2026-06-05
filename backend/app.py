from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
import pymysql
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import timedelta
import re
import os

app = Flask(__name__, static_folder='../frontend', static_url_path='')
app.secret_key = 'your-secret-key-here-change-in-production-2026'
app.permanent_session_lifetime = timedelta(hours=8)
CORS(app, supports_credentials=True)

# Конфигурация подключения к MySQL (localhost)
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",  # Ваш пароль от MySQL
    "database": "photostudio",  # ← ИЗМЕНИТЬ ЗДЕСЬ (было korochki)
    "charset": "utf8mb4",
    "cursorclass": pymysql.cursors.DictCursor
}

# ========== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ==========

def get_db_connection():
    return pymysql.connect(**DB_CONFIG)

def validate_login(login):
    return re.match(r'^[A-Za-z0-9]{6,}$', login) is not None

def validate_full_name(name):
    return re.match(r'^[A-Яа-яЁё\s\-]{2,}$', name) is not None

def validate_phone(phone):
    # Проверяем, что строка состоит только из цифр и имеет длину 10 или 11
    return phone.isdigit() and len(phone) in (10, 11)

def validate_email(email):
    return re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', email) is not None

# ========== МАРШРУТЫ ДЛЯ СТРАНИЦ ==========

@app.route('/')
def index():
    return send_from_directory('../frontend', 'login.html')

@app.route('/<path:filename>')
def serve_frontend(filename):
    return send_from_directory('../frontend', filename)

# ========== API МАРШРУТЫ ==========

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    login = data.get('login', '').strip()
    password = data.get('password', '')
    full_name = data.get('full_name', '').strip()
    phone = data.get('phone', '').strip()
    email = data.get('email', '').strip()
    
    # Валидация
    if not validate_login(login):
        return jsonify({'error': 'Логин должен содержать минимум 6 символов (латиница и цифры)'}), 400
    if len(password) < 8:
        return jsonify({'error': 'Пароль должен быть не менее 8 символов'}), 400
    if not validate_full_name(full_name):
        return jsonify({'error': 'ФИО должно содержать только буквы, пробелы и дефисы'}), 400
    if not validate_phone(phone):
        return jsonify({'error': 'Телефон должен содержать 10 или 11 цифр (только цифры)'}), 400
    if not validate_email(email):
        return jsonify({'error': 'Неверный формат email'}), 400
    
    password_hash = generate_password_hash(password)
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO users (login, password_hash, full_name, phone, email, role_id) VALUES (%s, %s, %s, %s, %s, 2)",
                (login, password_hash, full_name, phone, email)
            )
            conn.commit()
            return jsonify({'success': True, 'user_id': cur.lastrowid}), 200
    except pymysql.IntegrityError as e:
        if 'Duplicate entry' in str(e):
            return jsonify({'error': 'Пользователь с таким логином или email уже существует'}), 409
        return jsonify({'error': str(e)}), 400
    finally:
        conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    login = data.get('login', '').strip()
    password = data.get('password', '')
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, login, password_hash, role_id FROM users WHERE login = %s", (login,))
            user = cur.fetchone()
            
            if user and check_password_hash(user['password_hash'], password):
                session.permanent = True
                session['user_id'] = user['id']
                session['login'] = user['login']
                session['role_id'] = user['role_id']
                return jsonify({
                    'success': True,
                    'user_id': user['id'],
                    'login': user['login'],
                    'role_id': user['role_id']
                }), 200
            else:
                return jsonify({'error': 'Неверный логин или пароль'}), 401
    finally:
        conn.close()

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'success': True}), 200

@app.route('/api/me', methods=['GET'])
def get_current_user():
    if 'user_id' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    return jsonify({
        'user_id': session['user_id'],
        'login': session['login'],
        'role_id': session['role_id']
    }), 200

# ========== ЗАЯВКИ ДЛЯ ПОЛЬЗОВАТЕЛЯ ==========

@app.route('/api/applications', methods=['POST'])
def create_application():
    if 'user_id' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    
    data = request.get_json()
    package_type = data.get('package_type')
    duration_hours = data.get('duration_hours')
    start_date = data.get('start_date')
    payment_method_id = data.get('payment_method_id')
    
    # Валидация для варианта 16
    valid_packages = ['portrait', 'wedding', 'family', 'reportage']
    if package_type not in valid_packages:
        return jsonify({'error': 'Неверный тип съёмки'}), 400
    
    try:
        duration_hours = int(duration_hours)
        if not (1 <= duration_hours <= 8):
            return jsonify({'error': 'Длительность должна быть от 1 до 8 часов'}), 400
    except (TypeError, ValueError):
        return jsonify({'error': 'Неверный формат длительности'}), 400
    
    # Проверка даты (не ранее сегодня)
    from datetime import date
    if start_date < str(date.today()):
        return jsonify({'error': 'Дата не может быть в прошлом'}), 400
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """INSERT INTO applications 
                   (user_id, package_type, duration_hours, start_date, payment_method_id, status_id) 
                   VALUES (%s, %s, %s, %s, %s, 1)""",
                (session['user_id'], package_type, duration_hours, start_date, payment_method_id)
            )
            conn.commit()
            return jsonify({'success': True, 'application_id': cur.lastrowid}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/applications/my', methods=['GET'])
def get_my_applications():
    if 'user_id' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT a.id, a.package_type, a.duration_hours, a.start_date, 
                       pm.name as payment_method, s.name as status, a.created_at
                FROM applications a
                JOIN payment_methods pm ON pm.id = a.payment_method_id
                JOIN application_statuses s ON s.id = a.status_id
                WHERE a.user_id = %s
                ORDER BY a.created_at DESC
            """, (session['user_id'],))
            applications = cur.fetchall()
            return jsonify({'applications': applications}), 200
    finally:
        conn.close()

# ========== АДМИН-ПАНЕЛЬ ==========

@app.route('/api/admin/applications', methods=['GET'])
def admin_get_all_applications():
    if 'user_id' not in session or session.get('role_id') != 1:
        return jsonify({'error': 'Доступ запрещён'}), 403
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT a.id, u.login as user_login, u.full_name, a.package_type, 
                       a.duration_hours, a.start_date, 
                       pm.name as payment_method, s.name as status, a.created_at
                FROM applications a
                JOIN users u ON u.id = a.user_id
                JOIN payment_methods pm ON pm.id = a.payment_method_id
                JOIN application_statuses s ON s.id = a.status_id
                ORDER BY a.created_at DESC
            """)
            applications = cur.fetchall()
            return jsonify({'applications': applications}), 200
    finally:
        conn.close()

@app.route('/api/admin/applications/<int:app_id>/status', methods=['PATCH'])
def admin_update_status(app_id):
    if 'user_id' not in session or session.get('role_id') != 1:
        return jsonify({'error': 'Доступ запрещён'}), 403
    
    data = request.get_json()
    status_id = data.get('status_id')
    
    if status_id not in [1, 2, 3, 4]:
        return jsonify({'error': 'Неверный статус'}), 400
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE applications SET status_id = %s WHERE id = %s",
                (status_id, app_id)
            )
            conn.commit()
            return jsonify({'success': True}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

# ========== ОТЗЫВЫ ==========

@app.route('/api/reviews', methods=['POST'])
def add_review():
    if 'user_id' not in session:
        return jsonify({'error': 'Не авторизован'}), 401
    
    data = request.get_json()
    application_id = data.get('application_id')
    review_text = data.get('review_text')
    rating = data.get('rating')
    
    if not review_text or len(review_text) < 5:
        return jsonify({'error': 'Отзыв должен быть не менее 5 символов'}), 400
    
    if rating not in range(1, 6):
        return jsonify({'error': 'Оценка от 1 до 5'}), 400
    
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO reviews (user_id, application_id, review_text, rating) VALUES (%s, %s, %s, %s)",
                (session['user_id'], application_id, review_text, rating)
            )
            conn.commit()
            return jsonify({'success': True}), 200
    finally:
        conn.close()

@app.route('/api/reviews/<int:app_id>', methods=['GET'])
def get_reviews_for_application(app_id):
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT r.id, u.login, r.review_text, r.rating, r.created_at
                FROM reviews r
                JOIN users u ON u.id = r.user_id
                WHERE r.application_id = %s
                ORDER BY r.created_at DESC
            """, (app_id,))
            reviews = cur.fetchall()
            return jsonify({'reviews': reviews}), 200
    finally:
        conn.close()

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)