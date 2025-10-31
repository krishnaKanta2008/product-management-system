from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
import mysql.connector
from config import DB_CONFIG

app = Flask(__name__)
app.secret_key = "secret123"

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

def init_db():
    base = {k: DB_CONFIG[k] for k in DB_CONFIG if k != 'database'}
    conn = mysql.connector.connect(**base)
    cur = conn.cursor()
    cur.execute("CREATE DATABASE IF NOT EXISTS %s" % DB_CONFIG['database'])
    conn.close()
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS products (
            product_id INT AUTO_INCREMENT PRIMARY KEY,
            product_name VARCHAR(255) NOT NULL,
            category VARCHAR(100) NOT NULL,
            price DECIMAL(10,2) NOT NULL,
            quantity INT NOT NULL,
            description TEXT,
            added_on TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    conn.commit()
    conn.close()

@app.before_request
def _setup():
    init_db()

@app.route('/')
def index():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    query = "SELECT * FROM products"
    where = []
    params = []
    q = request.args.get('q', '').strip()
    if q:
        where.append("(product_name LIKE %s OR category LIKE %s)")
        like = f"%{q}%"
        params.extend([like, like])
    min_price = request.args.get('min', '').strip()
    max_price = request.args.get('max', '').strip()
    if min_price:
        where.append("price >= %s")
        params.append(min_price)
    if max_price:
        where.append("price <= %s")
        params.append(max_price)
    if where:
        query += " WHERE " + " AND ".join(where)
    query += " ORDER BY added_on DESC"
    cur.execute(query, params)
    products = cur.fetchall()
    conn.close()
    return render_template('index.html', products=products)

@app.route('/api/products')
def api_products():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    query = "SELECT * FROM products"
    where = []
    params = []
    q = request.args.get('q', '').strip()
    if q:
        where.append("(product_name LIKE %s OR category LIKE %s)")
        like = f"%{q}%"
        params.extend([like, like])
    min_price = request.args.get('min', '').strip()
    max_price = request.args.get('max', '').strip()
    if min_price:
        where.append("price >= %s")
        params.append(min_price)
    if max_price:
        where.append("price <= %s")
        params.append(max_price)
    if where:
        query += " WHERE " + " AND ".join(where)
    query += " ORDER BY added_on DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    conn.close()
    out = []
    for r in rows:
        if 'price' in r and r['price'] is not None:
            r['price'] = float(r['price'])
        if 'added_on' in r and r['added_on'] is not None:
            r['added_on'] = r['added_on'].isoformat()
        out.append(r)
    return jsonify(out)

@app.route('/add', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        name = request.form['name']
        category = request.form['category']
        price = request.form['price']
        quantity = request.form['quantity']
        description = request.form['description']

        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO products (product_name, category, price, quantity, description) VALUES (%s, %s, %s, %s, %s)",
            (name, category, price, quantity, description)
        )
        conn.commit()
        conn.close()
        flash('Product added successfully!', 'success')
        return redirect(url_for('index'))

    return render_template('add_product.html')

@app.route('/update/<int:id>', methods=['GET', 'POST'])
def update_product(id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM products WHERE product_id = %s", (id,))
    product = cur.fetchone()

    if request.method == 'POST':
        name = request.form['name']
        category = request.form['category']
        price = request.form['price']
        quantity = request.form['quantity']
        description = request.form['description']

        cur.execute("""
            UPDATE products
            SET product_name=%s, category=%s, price=%s, quantity=%s, description=%s
            WHERE product_id=%s
        """, (name, category, price, quantity, description, id))
        conn.commit()
        conn.close()
        flash('Product updated successfully!', 'info')
        return redirect(url_for('index'))

    conn.close()
    return render_template('update_product.html', product=product)

@app.route('/delete/<int:id>')
def delete_product(id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM products WHERE product_id = %s", (id,))
    conn.commit()
    conn.close()
    flash('Product deleted!', 'danger')
    return redirect(url_for('index'))

if __name__ == '__main__':
    app.run(debug=True)