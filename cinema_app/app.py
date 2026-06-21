from flask import Flask, render_template, jsonify, request, send_from_directory
from database import *
import qrcode
import io
import base64

app = Flask(__name__)
init_db()

# ===== РАЗДАЧА СТАТИКИ =====
@app.route('/static/<path:path>')
def send_static(path):
    return send_from_directory('static', path)

# ===== ГЕНЕРАЦИЯ QR-КОДА =====
def generate_qr(data):
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill='black', back_color='white')
    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    return base64.b64encode(buffer.getvalue()).decode('utf-8')

# ===== СТРАНИЦЫ =====
@app.route('/')
def index():
    movies = get_movies()
    return render_template('index.html', movies=movies)

@app.route('/movie/<int:movie_id>')
def movie_page(movie_id):
    movie = get_movie(movie_id)
    if not movie:
        return "Фильм не найден", 404
    return render_template('movie.html', movie=movie)

@app.route('/profile')
def profile():
    return render_template('profile.html')

@app.route('/payment/<int:booking_id>')
def payment_page(booking_id):
    booking = get_booking(booking_id)
    if not booking:
        return "Бронирование не найдено", 404
    return render_template('payment.html', booking=booking)

# ===== API =====
@app.route('/api/movies')
def api_movies():
    return jsonify(get_movies())

@app.route('/api/showtimes/<int:movie_id>')
def api_showtimes(movie_id):
    return jsonify(get_showtimes(movie_id))

@app.route('/api/seats/<int:showtime_id>')
def api_seats(showtime_id):
    ROWS = 8
    COLS = 10
    booked = get_booked_seats(showtime_id)
    booked_set = set(booked)
    showtime = get_showtime(showtime_id)
    
    seats = []
    for r in range(1, ROWS + 1):
        row = []
        for c in range(1, COLS + 1):
            row.append({
                'row': r,
                'col': c,
                'booked': (r, c) in booked_set
            })
        seats.append(row)
    
    return jsonify({
        'seats': seats,
        'price': showtime['price'] if showtime else 350
    })

@app.route('/api/book', methods=['POST'])
def api_book():
    data = request.json
    showtime_id = data.get('showtime_id')
    seats = data.get('seats', [])
    user_name = data.get('user_name', 'Гость')
    user_email = data.get('user_email')
    
    if not showtime_id or not seats:
        return jsonify({'success': False, 'message': 'Не хватает данных'}), 400
    
    if not user_email or '@' not in user_email:
        return jsonify({'success': False, 'message': 'Введите корректный email'}), 400
    
    booked = get_booked_seats(showtime_id)
    for seat in seats:
        if (seat['row'], seat['col']) in booked:
            return jsonify({
                'success': False,
                'message': f'Место {seat["row"]}-{seat["col"]} уже занято!'
            })
    
    booking_id, booking_code = create_booking(showtime_id, seats, user_name, user_email)
    
    # Генерация QR-кода
    qr_data = f"Билет #{booking_id}\nКод: {booking_code}\n{user_name}\nРяд {seats[0]['row']} Место {seats[0]['col']}"
    qr_base64 = generate_qr(qr_data)
    
    return jsonify({
        'success': True,
        'booking_id': booking_id,
        'booking_code': booking_code,
        'qr_code': qr_base64
    })

@app.route('/api/bookings/<email>')
def api_bookings(email):
    return jsonify(get_user_bookings(email))

@app.route('/api/cancel/<int:booking_id>', methods=['POST'])
def api_cancel(booking_id):
    data = request.json
    email = data.get('email')
    if not email:
        return jsonify({'success': False, 'message': 'Email не указан'}), 400
    
    success = cancel_booking(booking_id, email)
    if success:
        return jsonify({'success': True, 'message': 'Бронь отменена'})
    return jsonify({'success': False, 'message': 'Не найдено'}), 404

@app.route('/api/payment/<int:booking_id>', methods=['POST'])
def api_payment(booking_id):
    data = request.json
    card_number = data.get('card_number', '').replace(' ', '')
    
    if len(card_number) == 16 and card_number.isdigit():
        update_payment_status(booking_id, 'paid')
        return jsonify({'success': True, 'message': 'Оплата успешно проведена!'})
    else:
        return jsonify({'success': False, 'message': 'Неверный номер карты'}), 400

if __name__ == '__main__':
    app.run(debug=True, port=5000)