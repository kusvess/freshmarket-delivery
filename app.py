from flask import Flask, render_template, request, redirect, session
import sqlite3
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'freshmarket_secret_key'

# Подключение к базе данных
def get_db_connection():
    connection = sqlite3.connect('database/freshmarket.db')
    connection.row_factory = sqlite3.Row
    return connection

# Основные страницы
@app.route('/')
def home():
    return render_template('index.html')


@app.route('/catalog')
def catalog():
    user_id = session.get('user_id')
    category = request.args.get('category')

    connection = get_db_connection()

    if category:
        products = connection.execute(
            'SELECT * FROM products WHERE category = ?',
            (category,)
        ).fetchall()
    else:
        products = connection.execute(
            'SELECT * FROM products'
        ).fetchall()

    cart_quantities = {}

    if user_id:
        cart_items = connection.execute(
            '''
            SELECT product_id, quantity
            FROM cart
            WHERE user_id = ?
            ''',
            (user_id,)
        ).fetchall()

        for item in cart_items:
            cart_quantities[item['product_id']] = item['quantity']

    connection.close()

    return render_template(
        'catalog.html',
        products=products,
        cart_quantities=cart_quantities,
        selected_category=category
    )

# Регистрация и авторизация
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        full_name = request.form['full_name'].strip()
        phone = request.form['phone'].strip()
        email = request.form['email'].strip()
        password = request.form['password']

        connection = get_db_connection()

        existing_email = connection.execute(
            '''
            SELECT id
            FROM users
            WHERE email = ?
            ''',
            (email,)
        ).fetchone()

        if existing_email:
            connection.close()
            return render_template(
                'register.html',
                error='Пользователь с такой почтой уже зарегистрирован'
            )

        connection.execute(
            '''
            INSERT INTO users (full_name, phone, email, password, role)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (full_name, phone, email, password, 'client')
        )

        connection.commit()
        connection.close()

        return redirect('/login')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        connection = get_db_connection()
        user = connection.execute(
            '''
            SELECT *
            FROM users
            WHERE email = ? AND password = ?
            ''',
            (email, password)
        ).fetchone()
        connection.close()

        if user:
            session['user_id'] = user['id']
            session['user_name'] = user['full_name']
            session['role'] = user['role']
            return redirect('/catalog')

        return render_template(
            'login.html',
            error='Неверный email или пароль'
        )

    return render_template('login.html')


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

# Работа с корзиной
@app.route('/add_to_cart/<int:product_id>', methods=['POST'])
def add_to_cart(product_id):
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    connection = get_db_connection()

    item = connection.execute(
        '''
        SELECT *
        FROM cart
        WHERE user_id = ? AND product_id = ?
        ''',
        (user_id, product_id)
    ).fetchone()

    if item:
        connection.execute(
            '''
            UPDATE cart
            SET quantity = quantity + 1
            WHERE user_id = ? AND product_id = ?
            ''',
            (user_id, product_id)
        )
    else:
        connection.execute(
            '''
            INSERT INTO cart (user_id, product_id, quantity)
            VALUES (?, ?, 1)
            ''',
            (user_id, product_id)
        )

    connection.commit()
    connection.close()

    return redirect(request.form.get('next_url') or request.referrer or '/catalog')


@app.route('/increase_cart/<int:product_id>', methods=['POST'])
def increase_cart(product_id):
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    connection = get_db_connection()

    item = connection.execute(
        '''
        SELECT *
        FROM cart
        WHERE user_id = ? AND product_id = ?
        ''',
        (user_id, product_id)
    ).fetchone()

    if item:
        connection.execute(
            '''
            UPDATE cart
            SET quantity = quantity + 1
            WHERE user_id = ? AND product_id = ?
            ''',
            (user_id, product_id)
        )
    else:
        connection.execute(
            '''
            INSERT INTO cart (user_id, product_id, quantity)
            VALUES (?, ?, 1)
            ''',
            (user_id, product_id)
        )

    connection.commit()
    connection.close()

    return redirect(request.form.get('next_url') or request.referrer or '/cart')


@app.route('/decrease_cart/<int:product_id>', methods=['POST'])
def decrease_cart(product_id):
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    connection = get_db_connection()

    item = connection.execute(
        '''
        SELECT quantity
        FROM cart
        WHERE user_id = ? AND product_id = ?
        ''',
        (user_id, product_id)
    ).fetchone()

    if item and item['quantity'] > 1:
        connection.execute(
            '''
            UPDATE cart
            SET quantity = quantity - 1
            WHERE user_id = ? AND product_id = ?
            ''',
            (user_id, product_id)
        )
    else:
        connection.execute(
            '''
            DELETE FROM cart
            WHERE user_id = ? AND product_id = ?
            ''',
            (user_id, product_id)
        )

    connection.commit()
    connection.close()

    return redirect(request.form.get('next_url') or request.referrer or '/cart')


@app.route('/remove_from_cart/<int:product_id>', methods=['POST'])
def remove_from_cart(product_id):
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    connection = get_db_connection()

    connection.execute(
        '''
        DELETE FROM cart
        WHERE user_id = ? AND product_id = ?
        ''',
        (user_id, product_id)
    )

    connection.commit()
    connection.close()

    return redirect(request.referrer or '/cart')


@app.route('/cart')
def cart():
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    connection = get_db_connection()

    cart_items = connection.execute(
        '''
        SELECT
            products.id AS product_id,
            products.name,
            products.price,
            cart.quantity
        FROM cart
        JOIN products ON cart.product_id = products.id
        WHERE cart.user_id = ?
        ''',
        (user_id,)
    ).fetchall()

    total = sum(item['price'] * item['quantity'] for item in cart_items)

    connection.close()

    return render_template(
        'cart.html',
        cart_items=cart_items,
        total=total
    )

# Оформление заказа
@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    connection = get_db_connection()

    user = connection.execute(
        '''
        SELECT phone
        FROM users
        WHERE id = ?
        ''',
        (user_id,)
    ).fetchone()

    cart_items = connection.execute(
        '''
        SELECT
            products.id AS product_id,
            products.price,
            cart.quantity
        FROM cart
        JOIN products ON cart.product_id = products.id
        WHERE cart.user_id = ?
        ''',
        (user_id,)
    ).fetchall()

    if not cart_items:
        connection.close()
        return redirect('/catalog')

    if request.method == 'POST':
        address = request.form['address']
        phone = user['phone']
        total_price = sum(item['price'] * item['quantity'] for item in cart_items)

        created_at = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        cursor = connection.execute(
            '''
            INSERT INTO orders (user_id, address, phone, total_price, created_at)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (user_id, address, phone, total_price, created_at)
        )

        order_id = cursor.lastrowid

        for item in cart_items:
            connection.execute(
                '''
                INSERT INTO order_items (order_id, product_id, quantity, price)
                VALUES (?, ?, ?, ?)
                ''',
                (
                    order_id,
                    item['product_id'],
                    item['quantity'],
                    item['price']
                )
            )

        connection.execute(
            '''
            DELETE FROM cart
            WHERE user_id = ?
            ''',
            (user_id,)
        )

        connection.commit()
        connection.close()

        return render_template('checkout.html', success=True)

    connection.close()

    return render_template(
        'checkout.html',
        success=False,
        user=user
    )

# История и детали заказов
@app.route('/orders')
def orders():
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    connection = get_db_connection()

    orders = connection.execute(
        '''
        SELECT *
        FROM orders
        WHERE user_id = ?
        ORDER BY created_at DESC
        ''',
        (user_id,)
    ).fetchall()

    connection.close()

    return render_template('orders.html', orders=orders)


@app.route('/order/<int:order_id>')
def order_detail(order_id):
    user_id = session.get('user_id')

    if not user_id:
        return redirect('/login')

    connection = get_db_connection()

    if session.get('role') == 'admin':
        order = connection.execute(
            '''
            SELECT *
            FROM orders
            WHERE id = ?
            ''',
            (order_id,)
        ).fetchone()
    else:
        order = connection.execute(
            '''
            SELECT *
            FROM orders
            WHERE id = ? AND user_id = ?
            ''',
            (order_id, user_id)
        ).fetchone()

    if not order:
        connection.close()
        return redirect('/orders')

    items = connection.execute(
        '''
        SELECT
            products.name,
            order_items.quantity,
            order_items.price
        FROM order_items
        JOIN products ON order_items.product_id = products.id
        WHERE order_items.order_id = ?
        ''',
        (order_id,)
    ).fetchall()

    connection.close()

    return render_template(
        'order_detail.html',
        order=order,
        items=items
    )

# Админ-панель: заказы и статистика
@app.route('/admin/orders')
def admin_orders():
    if session.get('role') != 'admin':
        return redirect('/login')

    connection = get_db_connection()

    orders = connection.execute(
        '''
        SELECT 
            orders.id,
            users.full_name,
            orders.address,
            orders.phone,
            orders.total_price,
            orders.status,
            orders.created_at
        FROM orders
        JOIN users ON orders.user_id = users.id
        ORDER BY orders.id DESC
        '''
    ).fetchall()

    connection.close()

    return render_template('admin_orders.html', orders=orders)


@app.route('/admin/statistics')
def admin_statistics():
    if session.get('role') != 'admin':
        return redirect('/login')

    connection = get_db_connection()

    total_orders = connection.execute(
        "SELECT COUNT(*) FROM orders"
    ).fetchone()[0]

    new_orders = connection.execute(
        "SELECT COUNT(*) FROM orders WHERE status='Новый'"
    ).fetchone()[0]

    processing_orders = connection.execute(
        "SELECT COUNT(*) FROM orders WHERE status='В обработке'"
    ).fetchone()[0]

    delivery_orders = connection.execute(
        "SELECT COUNT(*) FROM orders WHERE status='Доставляется'"
    ).fetchone()[0]

    completed_orders = connection.execute(
        "SELECT COUNT(*) FROM orders WHERE status='Выполнен'"
    ).fetchone()[0]

    cancelled_orders = connection.execute(
        "SELECT COUNT(*) FROM orders WHERE status='Отменён'"
    ).fetchone()[0]

    revenue = connection.execute(
        "SELECT SUM(total_price) FROM orders WHERE status='Выполнен'"
    ).fetchone()[0]

    connection.close()

    if revenue is None:
        revenue = 0

    return render_template(
        'admin_statistics.html',
        total_orders=total_orders,
        new_orders=new_orders,
        processing_orders=processing_orders,
        delivery_orders=delivery_orders,
        completed_orders=completed_orders,
        cancelled_orders=cancelled_orders,
        revenue=revenue
    )


@app.route('/admin/order/<int:order_id>/status', methods=['POST'])
def update_order_status(order_id):
    if session.get('role') != 'admin':
        return redirect('/login')

    new_status = request.form['status']

    connection = get_db_connection()

    connection.execute(
        '''
        UPDATE orders
        SET status = ?
        WHERE id = ?
        ''',
        (new_status, order_id)
    )

    connection.commit()
    connection.close()

    return redirect('/admin/orders')

# Админ-панель: управление товарами
@app.route('/admin/products')
def admin_products():
    if session.get('role') != 'admin':
        return redirect('/login')

    connection = get_db_connection()

    products = connection.execute(
        '''
        SELECT *
        FROM products
        ORDER BY id DESC
        '''
    ).fetchall()

    connection.close()

    return render_template('admin_products.html', products=products)


@app.route('/admin/products/add', methods=['GET', 'POST'])
def add_product():
    if session.get('role') != 'admin':
        return redirect('/login')

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = request.form['price']
        category = request.form['category']
        image = request.form['image']

        connection = get_db_connection()

        connection.execute(
            '''
            INSERT INTO products (name, description, price, category, image)
            VALUES (?, ?, ?, ?, ?)
            ''',
            (name, description, price, category, image)
        )

        connection.commit()
        connection.close()

        return redirect('/admin/products')

    return render_template('product_form.html', product=None)


@app.route('/admin/products/edit/<int:product_id>', methods=['GET', 'POST'])
def edit_product(product_id):
    if session.get('role') != 'admin':
        return redirect('/login')

    connection = get_db_connection()

    product = connection.execute(
        '''
        SELECT *
        FROM products
        WHERE id = ?
        ''',
        (product_id,)
    ).fetchone()

    if request.method == 'POST':
        name = request.form['name']
        description = request.form['description']
        price = request.form['price']
        category = request.form['category']
        image = request.form['image']

        connection.execute(
            '''
            UPDATE products
            SET name = ?, description = ?, price = ?, category = ?, image = ?
            WHERE id = ?
            ''',
            (name, description, price, category, image, product_id)
        )

        connection.commit()
        connection.close()

        return redirect('/admin/products')

    connection.close()

    return render_template('product_form.html', product=product)


@app.route('/admin/products/delete/<int:product_id>', methods=['POST'])
def delete_product(product_id):
    if session.get('role') != 'admin':
        return redirect('/login')

    connection = get_db_connection()

    connection.execute(
        '''
        DELETE FROM products
        WHERE id = ?
        ''',
        (product_id,)
    )

    connection.commit()
    connection.close()

    return redirect('/admin/products')

# Запуск приложения
if __name__ == '__main__':
    app.run(debug=True)