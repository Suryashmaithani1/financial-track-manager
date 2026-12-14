from flask import Flask, render_template, request, redirect, session
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql

app = Flask(__name__)
app.secret_key = "suryash_finance_secret_key"

def get_db_connection():
    return pymysql.connect(
        host="localhost",
        user="root",
        password="root1234",  # apna MySQL password check kar lena
        database="finance_db",
        cursorclass=pymysql.cursors.DictCursor
    )

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = generate_password_hash(request.form["password"])

        conn = get_db_connection()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                (username, email, password)
            )
            conn.commit()
            conn.close()
            return redirect("/login")
        except Exception:
            conn.close()
            return render_template("register.html", error="Ye email pehle se registered hai!")

    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user["password"], password):
            session["user_id"] = user["id"]
            session["username"] = user["username"]
            return redirect("/")
        else:
            return render_template("login.html", error="Galat email ya password!")

    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/")
def index():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]
    selected_category = request.args.get("category", "All")
    selected_month = request.args.get("month", "")

    conn = get_db_connection()
    cursor = conn.cursor()

    query = "SELECT * FROM transactions WHERE user_id = %s"
    params = [user_id]

    if selected_category != "All":
        query += " AND category = %s"
        params.append(selected_category)

    if selected_month:
        query += " AND DATE_FORMAT(date, '%%Y-%%m') = %s"
        params.append(selected_month)

    query += " ORDER BY date DESC, id DESC"
    cursor.execute(query, params)
    transactions = cursor.fetchall()

    total_income = sum(float(t['amount']) for t in transactions if t['type'] == 'income')
    total_expense = sum(float(t['amount']) for t in transactions if t['type'] == 'expense')
    balance = total_income - total_expense

    category_totals = {}
    for t in transactions:
        if t['type'] == 'expense':
            cat = t['category']
            category_totals[cat] = category_totals.get(cat, 0) + float(t['amount'])

    conn.close()
    return render_template(
        "index.html",
        username=session["username"],
        transactions=transactions,
        income=round(total_income, 2),
        expense=round(total_expense, 2),
        balance=round(balance, 2),
        selected_category=selected_category,
        selected_month=selected_month,
        chart_labels=list(category_totals.keys()),
        chart_values=list(category_totals.values())
    )

@app.route("/add", methods=["POST"])
def add_transaction():
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]
    title = request.form["title"]
    amount = request.form["amount"]
    t_type = request.form["type"]
    category = request.form["category"]
    date = request.form["date"]

    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO transactions (user_id, title, amount, type, category, date) VALUES (%s, %s, %s, %s, %s, %s)",
        (user_id, title, amount, t_type, category, date)
    )
    conn.commit()
    conn.close()

    return redirect("/")

@app.route("/delete/<int:id>", methods=["POST"])
def delete_transaction(id):
    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM transactions WHERE id = %s AND user_id = %s", (id, user_id))
    conn.commit()
    conn.close()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)