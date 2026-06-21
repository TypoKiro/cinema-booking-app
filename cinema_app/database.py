import sqlite3
import random
import string

DB_NAME = 'cinema.db'

def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def generate_booking_code():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS movies (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            genre TEXT,
            rating REAL,
            poster TEXT,
            description TEXT,
            duration TEXT
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS showtimes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            movie_id INTEGER,
            date TEXT,
            time TEXT,
            hall INTEGER,
            price INTEGER,
            FOREIGN KEY (movie_id) REFERENCES movies(id)
        )
    ''')
    
    c.execute('''
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            showtime_id INTEGER,
            seat_row INTEGER,
            seat_col INTEGER,
            user_name TEXT,
            user_email TEXT,
            booking_code TEXT,
            payment_status TEXT DEFAULT 'pending',
            status TEXT DEFAULT 'active',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (showtime_id) REFERENCES showtimes(id)
        )
    ''')
    
    c.execute('SELECT COUNT(*) FROM movies')
    if c.fetchone()[0] == 0:
        movies = [
    ('Мстители: Секретные войны', 'Фантастика', 9.0, '/static/images/avengers.jpg', 'Новые Мстители против самых опасных врагов во вселенной', '160 мин'),
    ('Человек-паук 4', 'Фантастика', 8.8, '/static/images/spiderman.jpg', 'Новое приключение Питера Паркера в мультивселенной', '140 мин'),
    ('Матрица 5', 'Фантастика', 8.5, '/static/images/matrix.jpg', 'Новое измерение реальности. Нео возвращается', '148 мин'),
    ('Трансформеры: Начало', 'Фантастика', 8.2, '/static/images/transformers.jpg', 'История возникновения автоботов и десептиконов', '132 мин'),
    ('Форсаж 11', 'Боевик', 8.0, '/static/images/fastfurious.jpg', 'Заключительная часть легендарной саги', '145 мин')
]
        
        c.executemany('INSERT INTO movies (title, genre, rating, poster, description, duration) VALUES (?, ?, ?, ?, ?, ?)', movies)
        
        showtimes = [
            (1, '2026-06-21', '12:00', 1, 350),
            (1, '2026-06-21', '15:30', 1, 450),
            (1, '2026-06-22', '18:00', 1, 500),
            (2, '2026-06-21', '14:00', 2, 400),
            (2, '2026-06-21', '19:00', 2, 500),
            (3, '2026-06-21', '16:00', 3, 350),
            (3, '2026-06-22', '13:00', 3, 350),
            (4, '2026-06-21', '18:30', 1, 500),
            (4, '2026-06-22', '20:00', 1, 550),
            (5, '2026-06-21', '11:00', 2, 300)
        ]
        c.executemany('INSERT INTO showtimes (movie_id, date, time, hall, price) VALUES (?, ?, ?, ?, ?)', showtimes)
    
    conn.commit()
    conn.close()

def get_movies():
    conn = get_db()
    movies = conn.execute('SELECT * FROM movies').fetchall()
    conn.close()
    return [dict(m) for m in movies]

def get_movie(movie_id):
    conn = get_db()
    movie = conn.execute('SELECT * FROM movies WHERE id = ?', (movie_id,)).fetchone()
    conn.close()
    return dict(movie) if movie else None

def get_showtimes(movie_id=None):
    conn = get_db()
    if movie_id:
        showtimes = conn.execute('SELECT * FROM showtimes WHERE movie_id = ?', (movie_id,)).fetchall()
    else:
        showtimes = conn.execute('SELECT * FROM showtimes').fetchall()
    conn.close()
    return [dict(s) for s in showtimes]

def get_showtime(showtime_id):
    conn = get_db()
    showtime = conn.execute('SELECT * FROM showtimes WHERE id = ?', (showtime_id,)).fetchone()
    conn.close()
    return dict(showtime) if showtime else None

def get_booked_seats(showtime_id):
    conn = get_db()
    booked = conn.execute('SELECT seat_row, seat_col FROM bookings WHERE showtime_id = ? AND status = "active"', (showtime_id,)).fetchall()
    conn.close()
    return [(b['seat_row'], b['seat_col']) for b in booked]

def create_booking(showtime_id, seats, user_name, user_email):
    conn = get_db()
    c = conn.cursor()
    booking_code = generate_booking_code()
    
    for seat in seats:
        c.execute('''
            INSERT INTO bookings (showtime_id, seat_row, seat_col, user_name, user_email, booking_code)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (showtime_id, seat['row'], seat['col'], user_name, user_email, booking_code))
    
    conn.commit()
    booking_id = c.lastrowid
    conn.close()
    return booking_id, booking_code

def get_user_bookings(email):
    conn = get_db()
    bookings = conn.execute('''
        SELECT b.*, m.title, s.date, s.time, s.hall, s.price
        FROM bookings b
        JOIN showtimes s ON b.showtime_id = s.id
        JOIN movies m ON s.movie_id = m.id
        WHERE b.user_email = ? AND b.status = "active"
        ORDER BY b.created_at DESC
    ''', (email,)).fetchall()
    conn.close()
    return [dict(b) for b in bookings]

def get_booking(booking_id):
    conn = get_db()
    booking = conn.execute('''
        SELECT b.*, m.title, s.date, s.time, s.hall, s.price
        FROM bookings b
        JOIN showtimes s ON b.showtime_id = s.id
        JOIN movies m ON s.movie_id = m.id
        WHERE b.id = ?
    ''', (booking_id,)).fetchone()
    conn.close()
    return dict(booking) if booking else None

def cancel_booking(booking_id, email):
    conn = get_db()
    c = conn.cursor()
    c.execute('UPDATE bookings SET status = "cancelled" WHERE id = ? AND user_email = ?', (booking_id, email))
    affected = c.rowcount
    conn.commit()
    conn.close()
    return affected > 0

def update_payment_status(booking_id, status):
    conn = get_db()
    c = conn.cursor()
    c.execute('UPDATE bookings SET payment_status = ? WHERE id = ?', (status, booking_id))
    conn.commit()
    conn.close()