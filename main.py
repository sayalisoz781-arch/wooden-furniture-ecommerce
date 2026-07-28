from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'

# ------------------- Database Connection -------------------
def get_db_connection():
    return mysql.connector.connect(
        host="localhost",
        user="root",        # XAMPP default user
        password="",        # leave empty if you never set a root password
        database="furnix"   # the DB you created in phpMyAdmin
    )

# ------------------- Initialize Database -------------------
def init_db():
    conn = get_db_connection()
    c = conn.cursor()

    # Users table
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INT AUTO_INCREMENT PRIMARY KEY,
        username VARCHAR(100) UNIQUE NOT NULL,
        email VARCHAR(100) UNIQUE NOT NULL,
        password VARCHAR(255) NOT NULL,
        is_admin TINYINT DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # Products table
    c.execute('''CREATE TABLE IF NOT EXISTS products (
        id INT AUTO_INCREMENT PRIMARY KEY,
        name VARCHAR(255) NOT NULL,
        description TEXT,
        price DECIMAL(10,2) NOT NULL,
        image_url VARCHAR(255),
        category VARCHAR(100),
        stock INT DEFAULT 1,
        colors VARCHAR(255),
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )''')

    # Orders table
    c.execute('''CREATE TABLE IF NOT EXISTS orders (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        product_id INT,
        quantity INT,
        total_price DECIMAL(10,2),
        color VARCHAR(50),
        payment_method VARCHAR(50),
        status VARCHAR(50) DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    )''')

    # Cart table
    c.execute('''CREATE TABLE IF NOT EXISTS cart (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        product_id INT,
        quantity INT,
        color VARCHAR(50),
        FOREIGN KEY (user_id) REFERENCES users(id),
        FOREIGN KEY (product_id) REFERENCES products(id)
    )''')

    # Insert sample products
    sample_products = [
        ('Teak Wood Dining Table', 'Beautiful handcrafted teak wood dining table for 6 people', 25000, 'dining_table.jpg', 'Tables', 5, 'Natural,Dark Brown'),
        ('Oak Wood Bookshelf', 'Elegant oak wood bookshelf with 5 shelves', 15000, 'bookshelf.jpg', 'Storage', 8, 'Natural,White,Brown'),
        ('Pine Wood Bed Frame', 'Comfortable king size pine wood bed frame', 35000, 'bed_frame.jpg', 'Bedroom', 3, 'Natural,Dark Brown,White'),
        ('Mahogany Coffee Table', 'Premium mahogany coffee table with storage', 18000, 'coffee_table.jpg', 'Tables', 6, 'Natural,Black,Brown'),
        ('Cedar Wood Wardrobe', 'Spacious cedar wood wardrobe with mirror', 45000, 'wardrobe.jpg', 'Bedroom', 4, 'Natural,White,Brown'),
        ('Bamboo Study Desk', 'Eco-friendly bamboo study desk with drawers', 12000, 'study_desk.jpg', 'Office', 10, 'Natural,Light Brown'),
        ('Rosewood Sofa Set', 'Luxurious rosewood 3-seater sofa set', 55000, 'sofa_set.jpg', 'Living Room', 2, 'Natural,Dark Brown,Cream'),
        ('Walnut Wood TV Stand', 'Modern walnut wood TV stand with cabinets', 22000, 'tv_stand.jpg', 'Living Room', 7, 'Natural,Black,Brown'),
        ('Cherry Wood Dining Chair', 'Comfortable cherry wood dining chair set of 4', 16000, 'dining_chair.jpg', 'Chairs', 12, 'Natural,Red,Brown'),
        ('Maple Wood Side Table', 'Compact maple wood side table', 8000, 'side_table.jpg', 'Tables', 15, 'Natural,White,Light Brown'),
        ('Birch Wood Storage Chest', 'Traditional birch wood storage chest', 14000, 'storage_chest.jpg', 'Storage', 6, 'Natural,White,Gray'),
        ('Ash Wood Bar Stool', 'Stylish ash wood bar stool set of 2', 10000, 'bar_stool.jpg', 'Chairs', 8, 'Natural,Black,Brown'),
        ('Poplar Wood Kitchen Cabinet', 'Durable poplar wood kitchen cabinet', 28000, 'kitchen_cabinet.jpg', 'Kitchen', 5, 'White,Natural,Gray'),
        ('Elm Wood Rocking Chair', 'Classic elm wood rocking chair', 20000, 'rocking_chair.jpg', 'Chairs', 4, 'Natural,Brown,Dark Brown'),
        ('Chestnut Wood Shoe Rack', 'Multi-tier chestnut wood shoe rack', 7000, 'shoe_rack.jpg', 'Storage', 10, 'Natural,Brown,White')
    ]

    c.execute("SELECT COUNT(*) FROM products")
    if c.fetchone()[0] == 0:
        c.executemany('''INSERT INTO products 
            (name, description, price, image_url, category, stock, colors) 
            VALUES (%s, %s, %s, %s, %s, %s, %s)''', sample_products)

    # Create admin user if not exists
    c.execute("SELECT COUNT(*) FROM users WHERE username = %s", ('admin',))
    if c.fetchone()[0] == 0:
        admin_password = generate_password_hash('admin123')
        c.execute("INSERT INTO users (username, email, password, is_admin) VALUES (%s, %s, %s, %s)", 
                  ('admin', 'admin@woodenfurniture.com', admin_password, 1))

    conn.commit()
    conn.close()


# ------------------- Routes -------------------
@app.route('/')
def index():
    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    c.execute('SELECT * FROM products LIMIT 6')
    featured_products = c.fetchall()
    conn.close()
    return render_template('index.html', products=featured_products)

@app.route('/products')
def products():
    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    c.execute('SELECT * FROM products')
    all_products = c.fetchall()
    conn.close()
    return render_template('products.html', products=all_products)

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    c.execute('SELECT * FROM products WHERE id = %s', (product_id,))
    product = c.fetchone()
    conn.close()
    return render_template('product_detail.html', product=product)


# ------------------- Placeholder Pages -------------------
@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/contact')
def contact():
    return render_template('contact.html')


# ------------------- Auth Routes -------------------
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        conn = get_db_connection()
        c = conn.cursor(dictionary=True)
        c.execute('SELECT * FROM users WHERE username = %s', (username,))
        user = c.fetchone()
        conn.close()

        if user and check_password_hash(user['password'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            flash('Login successful!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password!', 'error')

    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']

        conn = get_db_connection()
        c = conn.cursor(dictionary=True)
        c.execute('SELECT * FROM users WHERE username = %s OR email = %s', (username, email))
        if c.fetchone():
            flash('Username or email already exists!', 'error')
            conn.close()
            return render_template('register.html')

        hashed_password = generate_password_hash(password)
        c.execute('INSERT INTO users (username, email, password) VALUES (%s, %s, %s)',
                  (username, email, hashed_password))
        conn.commit()
        conn.close()

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))

    return render_template('register.html')


# ------------------- Dashboard -------------------
@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    if session.get('is_admin'):
        return redirect(url_for('admin_dashboard'))
    else:
        return redirect(url_for('user_dashboard'))

# ------------------- User Dashboard (show user's orders) -------------------
@app.route('/dashboard')
@app.route('/user_dashboard')
def user_dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor(dictionary=True)

    # select order rows with product name & image
    c.execute('''
        SELECT o.id, o.quantity, o.total_price, o.color, o.payment_method, o.status, o.created_at,
               p.name AS product_name, p.image_url
        FROM orders o
        LEFT JOIN products p ON o.product_id = p.id
        WHERE o.user_id = %s
        ORDER BY o.created_at DESC
    ''', (session['user_id'],))
    rows = c.fetchall()
    conn.close()

    # build safe list of orders (format numbers & dates in Python)
    orders = []
    for r in rows:
        total_price = float(r.get('total_price') or 0)
        created_at = r.get('created_at')
        created_str = created_at.strftime("%Y-%m-%d %H:%M:%S") if created_at else ''
        # build static image URL (fallback to placeholder if missing)
        image_filename = r.get('image_url') or 'placeholder.jpg'
        # use url_for to produce correct static path
        image_url = url_for('static', filename='images/' + image_filename)

        orders.append({
            'id': r.get('id'),
            'product_name': r.get('product_name') or 'Unknown Product',
            'image_url': image_url,
            'quantity': r.get('quantity') or 0,
            'total_price': total_price,
            'total_str': "{:,.0f}".format(total_price),
            'color': r.get('color') or '',
            'payment_method': (r.get('payment_method') or '').replace('_', ' ').title(),
            'status': (r.get('status') or 'pending').lower(),
            'created_at': created_str
        })

    return render_template('user_dashboard.html', orders=orders)


@app.route('/admin_dashboard')
def admin_dashboard():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor(dictionary=True)

    # Stats
    c.execute('SELECT COUNT(*) AS cnt FROM orders')
    total_orders = c.fetchone()['cnt']

    c.execute('SELECT SUM(total_price) AS revenue FROM orders')
    total_revenue = c.fetchone()['revenue'] or 0

    c.execute('SELECT COUNT(*) AS cnt FROM products')
    total_products = c.fetchone()['cnt']

    c.execute('SELECT COUNT(*) AS cnt FROM users WHERE is_admin = 0')
    total_users = c.fetchone()['cnt']

    # Fetch recent orders and convert to dictionary for template
    c.execute('''
        SELECT o.id, u.username AS customer_name, p.name AS product_name,
               o.quantity, o.total_price AS total, o.status, o.created_at AS date
        FROM orders o
        JOIN users u ON o.user_id = u.id
        JOIN products p ON o.product_id = p.id
        ORDER BY o.created_at DESC
        LIMIT 10
    ''')
    recent_orders = []
    for row in c.fetchall():
        recent_orders.append({
            "id": row['id'],
            "customer_name": row['customer_name'],
            "product_name": row['product_name'],
            "quantity": row['quantity'],
            "total": row['total'],
            "status": row['status'],
            "date": row['date'].strftime("%Y-%m-%d %H:%M:%S")
        })

    conn.close()

    return render_template(
        'admin_dashboard.html',
        total_orders=total_orders,
        total_revenue=total_revenue,
        total_products=total_products,
        total_users=total_users,
        recent_orders=recent_orders
    )
# ------------------- View All Orders -------------------
@app.route('/admin/orders')
def admin_orders():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    c.execute('''
        SELECT o.id, u.username AS customer_name, p.name AS product_name,
               o.quantity, o.total_price AS total, o.status, o.created_at AS date
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.id
        LEFT JOIN products p ON o.product_id = p.id
        ORDER BY o.created_at DESC
    ''')
    
    orders = []
    for row in c.fetchall():
        orders.append({
            "id": row['id'],
            "customer_name": row['customer_name'] or "Unknown User",
            "product_name": row['product_name'] or "Unknown Product",
            "quantity": row['quantity'],
            "total": row['total'],
            "status": row['status'],
            "date": row['date'].strftime("%Y-%m-%d %H:%M:%S")
        })

    conn.close()
    return render_template('admin_orders.html', orders=orders)
# ------------------- View All Users -------------------
@app.route('/admin/users')
def admin_users():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    c.execute('SELECT id, username, email, created_at FROM users WHERE is_admin=0')
    users = []
    for row in c.fetchall():
        users.append({
            "id": row['id'],
            "username": row['username'],
            "email": row['email'],
            "created_at": row['created_at'].strftime("%Y-%m-%d %H:%M:%S")
        })
    conn.close()
    return render_template('admin_users.html', users=users)

# ------------------- Admin: Manage Products -------------------
@app.route('/admin/products')
def admin_products():
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    c.execute('SELECT * FROM products ORDER BY created_at DESC')
    products = c.fetchall()
    conn.close()
    return render_template('admin_products.html', products=products)

@app.route('/admin/delete_product/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor()
    c.execute('DELETE FROM products WHERE id=%s', (product_id,))
    conn.commit()
    conn.close()
    flash('Product deleted successfully!', 'success')
    return redirect(url_for('admin_products'))

@app.route('/admin/edit_product/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor(dictionary=True)

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = request.form['price']
        category = request.form['category']
        stock = request.form['stock']
        colors = request.form['colors']

        c.execute('''
            UPDATE products
            SET name=%s, description=%s, price=%s, category=%s, stock=%s, colors=%s
            WHERE id=%s
        ''', (name, description, price, category, stock, colors, product_id))
        conn.commit()
        conn.close()
        flash('Product updated successfully!', 'success')
        return redirect(url_for('admin_products'))

    c.execute('SELECT * FROM products WHERE id=%s', (product_id,))
    product = c.fetchone()
    conn.close()
    return render_template('admin_edit_product.html', product=product)




# ------------------- Cart & Orders -------------------
@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    if 'user_id' not in session:
        flash('Please login first to add items to cart!', 'error')
        return redirect(request.referrer or url_for('login'))

    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 1))
    color = request.form.get('color', '')

    conn = get_db_connection()
    c = conn.cursor()
    c.execute('SELECT * FROM cart WHERE user_id=%s AND product_id=%s AND color=%s',
              (session['user_id'], product_id, color))
    existing = c.fetchone()
    if existing:
        c.execute('UPDATE cart SET quantity = quantity + %s WHERE id=%s', (quantity, existing[0]))
    else:
        c.execute('INSERT INTO cart (user_id, product_id, quantity, color) VALUES (%s,%s,%s,%s)',
                  (session['user_id'], product_id, quantity, color))
    conn.commit()
    conn.close()
    flash('Product added to cart!', 'success')
    return redirect(request.referrer or url_for('products'))

@app.route('/cart')
def cart():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    c.execute('''SELECT c.*, p.name, p.price, p.image_url FROM cart c 
                 JOIN products p ON c.product_id = p.id 
                 WHERE c.user_id = %s''', (session['user_id'],))
    cart_items = c.fetchall()
    conn.close()
    return render_template('cart.html', cart_items=cart_items)

# ------------------- Payment -------------------
@app.route('/payment')
def payment():
    if 'user_id' not in session:
        return redirect(url_for('login'))

    # Fetch cart items for the logged-in user
    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    c.execute('''
        SELECT c.*, p.name, p.price, p.image_url 
        FROM cart c
        JOIN products p ON c.product_id = p.id
        WHERE c.user_id = %s
    ''', (session['user_id'],))
    cart_items = c.fetchall()
    conn.close()

    # Calculate total amount in Python
    total_amount = sum(item['price'] * item['quantity'] for item in cart_items)

    return render_template('payment.html', cart_items=cart_items, total_amount=total_amount)

@app.route('/process_payment', methods=['POST'])
def process_payment():
    if 'user_id' not in session:
        flash("Please login first!", "error")
        return redirect(url_for('login'))

    payment_method = request.form.get('payment_method')
    card_number = request.form.get('card_number')
    expiry = request.form.get('expiry')
    cvv = request.form.get('cvv')

    # Validate form
    if not payment_method:
        flash("Please select a payment method!", "error")
        return redirect(url_for('payment'))
    
    # Only validate card details if method is card
    if payment_method in ["Credit Card", "Debit Card"]:
        if not card_number or not expiry or not cvv:
            flash("Please fill all card details!", "error")
            return redirect(url_for('payment'))

    # Insert orders into database
    conn = get_db_connection()
    c = conn.cursor(dictionary=True)
    
    # Get cart items for this user
    c.execute('''
        SELECT c.*, p.price 
        FROM cart c
        JOIN products p ON c.product_id = p.id
        WHERE c.user_id = %s
    ''', (session['user_id'],))
    cart_items = c.fetchall()

    # Insert each item as an order
    for item in cart_items:
        total_price = item['price'] * item['quantity']
        c.execute('''
            INSERT INTO orders (user_id, product_id, quantity, total_price, color, payment_method, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        ''', (
            session['user_id'], 
            item['product_id'], 
            item['quantity'], 
            total_price, 
            item['color'], 
            payment_method, 
            'Pending'
        ))

    # Clear cart after placing order
    c.execute('DELETE FROM cart WHERE user_id=%s', (session['user_id'],))

    conn.commit()
    conn.close()

    flash("Payment processed successfully! Your order has been placed.", "success")
    return redirect(url_for('success_page'))


# -------------- Success Page ------------------
@app.route('/success')
def success_page():
    return render_template('success.html')


# ------------------- Logout -------------------
@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))


# ------------------- Run App -------------------
if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
# ------------------- Admin: Edit Order -------------------
@app.route('/admin/orders/edit/<int:order_id>', methods=['GET', 'POST'])
def edit_order(order_id):
    # same admin check pattern as other admin routes
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor(dictionary=True)

    if request.method == 'POST':
        new_status = request.form.get('status', 'pending')
        c.execute('UPDATE orders SET status=%s WHERE id=%s', (new_status, order_id))
        conn.commit()
        conn.close()
        flash('Order updated successfully!', 'success')
        return redirect(url_for('admin_orders'))

    # fetch order with related user/product names
    c.execute('''
        SELECT o.id, o.user_id, o.product_id, o.quantity, o.total_price,
               o.color, o.payment_method, o.status, o.created_at,
               u.username AS customer_name, p.name AS product_name
        FROM orders o
        LEFT JOIN users u ON o.user_id = u.id
        LEFT JOIN products p ON o.product_id = p.id
        WHERE o.id = %s
    ''', (order_id,))
    order = c.fetchone()
    conn.close()

    if not order:
        flash('Order not found.', 'error')
        return redirect(url_for('admin_orders'))

    return render_template('edit_order.html', order=order)


@app.route('/admin/orders/edit/<int:order_id>', methods=['GET', 'POST'])
def edit_order(order_id):
    # Ensure admin is logged in
    if 'user_id' not in session or not session.get('is_admin'):
        return redirect(url_for('login'))

    conn = get_db_connection()
    c = conn.cursor()

    if request.method == 'POST':
        # Get updated values from the form
        status = request.form['status']
        c.execute('UPDATE orders SET status=? WHERE id=?', (status, order_id))
        conn.commit()
        conn.close()
        flash('Order updated successfully!', 'success')
        return redirect(url_for('admin_dashboard'))

    # GET request: fetch order details to display in form
    c.execute('SELECT * FROM orders WHERE id=?', (order_id,))
    order = c.fetchone()
    conn.close()
    return render_template('edit_order.html', order=order)
