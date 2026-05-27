from flask import (
    Flask,
    render_template,
    request,
    redirect,
    session,
    flash,
    url_for,
    send_file
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from functools import wraps
from database import get_connection, init_db

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer
)

from reportlab.lib.styles import getSampleStyleSheet

import sqlite3
import random
import io

app = Flask(__name__)

app.secret_key = "SUPER_SECRET_KEY"

init_db()


# ======================================================
# LOGIN REQUIRED
# ======================================================

def login_required(f):

    @wraps(f)

    def decorated_function(*args, **kwargs):

        if "user_id" not in session:

            flash("Please login first!", "danger")

            return redirect(url_for("login"))

        return f(*args, **kwargs)

    return decorated_function


# ======================================================
# GENERATE ACCOUNT NUMBER
# ======================================================

def generate_account_number():

    conn = get_connection()

    cursor = conn.cursor()

    while True:

        account_number = str(
            random.randint(1000000000, 9999999999)
        )

        cursor.execute("""
            SELECT id
            FROM users
            WHERE account_number = ?
        """, (account_number,))

        existing = cursor.fetchone()

        if not existing:

            conn.close()

            return account_number

# ======================================================
# SAVE TRANSACTION
# ======================================================

def save_transaction(user_id, transaction_type, amount, balance):

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO transactions
        (
            user_id,
            transaction_type,
            amount,
            balance_after
        )

        VALUES (?, ?, ?, ?)
    """, (
        user_id,
        transaction_type,
        amount,
        balance
    ))

    conn.commit()

    conn.close()


# ======================================================
# HOME
# ======================================================

@app.route("/")
def welcome():

    return render_template("welcome.html")


# ======================================================
# REGISTER
# ======================================================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        username = request.form["username"].strip()

        pin = request.form["pin"].strip()

        if username == "":

            flash("Username required!", "danger")

            return redirect(url_for("register"))

        if len(pin) != 4 or not pin.isdigit():

            flash("PIN must be 4 digits!", "danger")

            return redirect(url_for("register"))

        hashed_pin = generate_password_hash(pin)

        account_number = generate_account_number()

        try:

            conn = get_connection()

            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO users
                (
                    username,
                    account_number,
                    pin,
                    balance
                )

                VALUES (?, ?, ?, ?)
            """, (
                username,
                account_number,
                hashed_pin,
                1000
            ))

            conn.commit()

            conn.close()

            flash("Registration successful!", "success")

            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            flash("Username already exists!", "danger")

    return render_template("register.html")


# ======================================================
# LOGIN
# ======================================================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form["username"]

        pin = request.form["pin"]

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM users
            WHERE username = ?
        """, (username,))

        user = cursor.fetchone()

        conn.close()

        if user and check_password_hash(user["pin"], pin):

            session["user_id"] = user["id"]

            session["username"] = user["username"]

            flash("Login successful!", "success")

            return redirect(url_for("dashboard"))

        else:

            flash("Invalid credentials!", "danger")

    return render_template("login.html")


# ======================================================
# DASHBOARD
# ======================================================

@app.route("/dashboard")
@login_required
def dashboard():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM users
        WHERE id = ?
    """, (session["user_id"],))

    user = cursor.fetchone()

    cursor.execute("""
        SELECT *
        FROM transactions
        WHERE user_id = ?
        ORDER BY transaction_date DESC
        LIMIT 5
    """, (session["user_id"],))

    transactions = cursor.fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        user=user,
        transactions=transactions
    )


# ======================================================
# BALANCE
# ======================================================

@app.route("/balance")
@login_required
def balance():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT balance
        FROM users
        WHERE id = ?
    """, (session["user_id"],))

    user = cursor.fetchone()

    conn.close()

    return render_template(
        "balance.html",
        balance=user["balance"]
    )


# ======================================================
# DEPOSIT
# ======================================================

@app.route("/deposit", methods=["GET", "POST"])
@login_required
def deposit():

    if request.method == "POST":

        try:

            amount = float(request.form["amount"])

            if amount <= 0:

                flash("Invalid amount!", "danger")

                return redirect(url_for("deposit"))

            conn = get_connection()

            cursor = conn.cursor()

            cursor.execute("""
                SELECT balance
                FROM users
                WHERE id = ?
            """, (session["user_id"],))

            user = cursor.fetchone()

            current_balance = user["balance"]

            new_balance = current_balance + amount

            cursor.execute("""
                UPDATE users
                SET balance = ?
                WHERE id = ?
            """, (
                new_balance,
                session["user_id"]
            ))

            conn.commit()

            conn.close()

            save_transaction(
                session["user_id"],
                "Deposit",
                amount,
                new_balance
            )

            flash("Deposit successful!", "success")

            return redirect(url_for("dashboard"))

        except:

            flash("Invalid input!", "danger")

    return render_template("deposit.html")


# ======================================================
# WITHDRAW
# ======================================================

@app.route("/withdraw", methods=["GET", "POST"])
@login_required
def withdraw():

    if request.method == "POST":

        try:

            amount = float(request.form["amount"])

            conn = get_connection()

            cursor = conn.cursor()

            cursor.execute("""
                SELECT balance
                FROM users
                WHERE id = ?
            """, (session["user_id"],))

            user = cursor.fetchone()

            current_balance = user["balance"]

            if amount > current_balance:

                flash("Insufficient balance!", "danger")

                return redirect(url_for("withdraw"))

            new_balance = current_balance - amount

            cursor.execute("""
                UPDATE users
                SET balance = ?
                WHERE id = ?
            """, (
                new_balance,
                session["user_id"]
            ))

            conn.commit()

            conn.close()

            save_transaction(
                session["user_id"],
                "Withdraw",
                amount,
                new_balance
            )

            flash("Withdrawal successful!", "success")

            return redirect(url_for("dashboard"))

        except:

            flash("Invalid withdrawal!", "danger")

    return render_template("withdraw.html")


# ======================================================
# TRANSFER
# ======================================================

@app.route("/transfer", methods=["GET", "POST"])
@login_required
def transfer():

    if request.method == "POST":

        account_number = request.form["account_number"]

        amount = float(request.form["amount"])

        conn = get_connection()

        cursor = conn.cursor()

        # Sender

        cursor.execute("""
            SELECT *
            FROM users
            WHERE id = ?
        """, (session["user_id"],))

        sender = cursor.fetchone()

        # Receiver

        cursor.execute("""
            SELECT *
            FROM users
            WHERE account_number = ?
        """, (account_number,))

        receiver = cursor.fetchone()

        if receiver is None:

            flash("Receiver not found!", "danger")

            return redirect(url_for("transfer"))

        if amount > sender["balance"]:

            flash("Insufficient balance!", "danger")

            return redirect(url_for("transfer"))

        sender_balance = sender["balance"] - amount

        receiver_balance = receiver["balance"] + amount

        # Update sender

        cursor.execute("""
            UPDATE users
            SET balance = ?
            WHERE id = ?
        """, (
            sender_balance,
            sender["id"]
        ))

        # Update receiver

        cursor.execute("""
            UPDATE users
            SET balance = ?
            WHERE id = ?
        """, (
            receiver_balance,
            receiver["id"]
        ))

        conn.commit()

        conn.close()

        save_transaction(
            sender["id"],
            "Transfer Sent",
            amount,
            sender_balance
        )

        save_transaction(
            receiver["id"],
            "Transfer Received",
            amount,
            receiver_balance
        )

        flash("Transfer successful!", "success")

        return redirect(url_for("dashboard"))

    return render_template("transfer.html")


# ======================================================
# STATEMENT
# ======================================================

@app.route("/statement")
@login_required
def statement():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM transactions
        WHERE user_id = ?
        ORDER BY transaction_date DESC
    """, (session["user_id"],))

    transactions = cursor.fetchall()

    conn.close()

    return render_template(
        "statement.html",
        transactions=transactions
    )


# ======================================================
# CHANGE PIN
# ======================================================

@app.route("/change_pin", methods=["GET", "POST"])
@login_required
def change_pin():

    if request.method == "POST":

        old_pin = request.form["old_pin"]

        new_pin = request.form["new_pin"]

        conn = get_connection()

        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM users
            WHERE id = ?
        """, (session["user_id"],))

        user = cursor.fetchone()

        if check_password_hash(user["pin"], old_pin):

            hashed_pin = generate_password_hash(new_pin)

            cursor.execute("""
                UPDATE users
                SET pin = ?
                WHERE id = ?
            """, (
                hashed_pin,
                session["user_id"]
            ))

            conn.commit()

            conn.close()

            flash("PIN changed!", "success")

            return redirect(url_for("dashboard"))

        else:

            flash("Incorrect old PIN!", "danger")

    return render_template("change_pin.html")


# ======================================================
# PROFILE
# ======================================================

@app.route("/profile")
@login_required
def profile():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM users
        WHERE id = ?
    """, (session["user_id"],))

    user = cursor.fetchone()

    conn.close()

    return render_template(
        "profile.html",
        user=user
    )


# ======================================================
# DELETE ACCOUNT
# ======================================================

@app.route("/delete_account")
@login_required
def delete_account():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM transactions
        WHERE user_id = ?
    """, (session["user_id"],))

    cursor.execute("""
        DELETE FROM users
        WHERE id = ?
    """, (session["user_id"],))

    conn.commit()

    conn.close()

    session.clear()

    flash("Account deleted!", "warning")

    return redirect(url_for("welcome"))


# ======================================================
# DOWNLOAD PDF
# ======================================================

@app.route("/download_statement")
@login_required
def download_statement():

    conn = get_connection()

    cursor = conn.cursor()

    cursor.execute("""
        SELECT *
        FROM transactions
        WHERE user_id = ?
    """, (session["user_id"],))

    transactions = cursor.fetchall()

    conn.close()

    buffer = io.BytesIO()

    doc = SimpleDocTemplate(buffer)

    styles = getSampleStyleSheet()

    elements = []

    title = Paragraph(
        "ATM Statement",
        styles["Title"]
    )

    elements.append(title)

    elements.append(Spacer(1, 20))

    for tx in transactions:

        text = f"""
        {tx['transaction_type']} |
        Amount: ₹{tx['amount']} |
        Balance: ₹{tx['balance_after']}
        """

        elements.append(
            Paragraph(text, styles["BodyText"])
        )

        elements.append(Spacer(1, 10))

    doc.build(elements)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name="statement.pdf",
        mimetype="application/pdf"
    )


# ======================================================
# LOGOUT
# ======================================================

@app.route("/logout")
def logout():

    session.clear()

    flash("Logged out!", "info")

    return render_template("logout.html")


# ======================================================
# RUN APP
# ======================================================

if __name__ == "__main__":

    app.run(
    debug=True,
    threaded=True,
    use_reloader=False
)