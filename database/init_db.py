import sqlite3

connection = sqlite3.connect('database/freshmarket.db')
cursor = connection.cursor()

cursor.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'client'
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    price REAL NOT NULL,
    description TEXT,
    image TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS cart (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL DEFAULT 1,
    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    address TEXT NOT NULL,
    phone TEXT NOT NULL,
    total_price REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'Новый',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS order_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id INTEGER NOT NULL,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    price REAL NOT NULL,
    FOREIGN KEY (order_id) REFERENCES orders(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
)
''')

products = [
    ('Яблоки', 'Фрукты', 120, 'Свежие яблоки, 1 кг', 'apple.jpg'),
    ('Бананы', 'Фрукты', 95, 'Спелые бананы, 1 кг', 'banana.jpg'),

    ('Помидоры', 'Овощи', 140, 'Свежие помидоры, 1 кг', 'tomato.jpg'),
    ('Огурцы', 'Овощи', 110, 'Огурцы свежие, 1 кг', 'cucumber.jpg'),
    ('Картофель', 'Овощи', 60, 'Картофель, 1 кг', 'potato.jpg'),
    ('Морковь', 'Овощи', 55, 'Морковь свежая, 1 кг', 'carrot.jpg'),

    ('Молоко', 'Молочные продукты', 89, 'Молоко 2,5%, 1 л', 'milk.jpg'),
    ('Сыр', 'Молочные продукты', 230, 'Сыр российский, 200 г', 'cheese.jpg'),
    ('Йогурт', 'Молочные продукты', 75, 'Йогурт натуральный, 250 г', 'yogurt.jpg'),
    ('Масло', 'Молочные продукты', 160, 'Масло сливочное, 180 г', 'butter.jpg'),

    ('Хлеб', 'Выпечка', 45, 'Хлеб пшеничный', 'bread.jpg'),

    ('Куриное филе', 'Мясо', 320, 'Куриное филе охлаждённое, 1 кг', 'chicken.jpg'),
    ('Говядина', 'Мясо', 620, 'Говядина охлаждённая, 1 кг', 'beef.jpg'),
    ('Рыба', 'Рыба', 390, 'Филе рыбы, 1 кг', 'fish.jpg'),

    ('Яйца', 'Бакалея', 120, 'Яйца куриные, 10 шт', 'eggs.jpg'),
    ('Рис', 'Бакалея', 95, 'Рис длиннозёрный, 900 г', 'rice.jpg'),
    ('Макароны', 'Бакалея', 85, 'Макароны, 450 г', 'pasta.jpg'),

    ('Сок', 'Напитки', 130, 'Яблочный сок, 1 л', 'juice.jpg'),
    ('Вода', 'Напитки', 45, 'Питьевая вода, 1,5 л', 'water.jpg'),
    ('Чай', 'Напитки', 180, 'Чай чёрный, 100 г', 'tea.jpg')
]

cursor.executemany('''
INSERT INTO products (name, category, price, description, image)
SELECT ?, ?, ?, ?, ?
WHERE NOT EXISTS (
    SELECT 1 FROM products WHERE name = ?
)
''', [(p[0], p[1], p[2], p[3], p[4], p[0]) for p in products])

cursor.execute('''
INSERT INTO users (full_name, phone, email, password, role)
SELECT ?, ?, ?, ?, ?
WHERE NOT EXISTS (
    SELECT 1 FROM users WHERE email = ?
)
''', (
    'Администратор',
    '+7 999 000-00-00',
    'admin@freshmarket.ru',
    'admin123',
    'admin',
    'admin@freshmarket.ru'
))

connection.commit()
connection.close()

print('База данных успешно создана!')