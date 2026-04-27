import os
from flask import Flask, request, render_template_string, session, redirect, url_for, flash

# --- Application Setup ---
app = Flask(__name__)
# In a real application, this would be a long, random, and secret string.
app.secret_key = os.urandom(24)

# --- In-Memory Database ---
# Simulates a database of user accounts and their balances.
users = {
    "user1": {"id": "user1", "name": "Alice", "balance": 1000},
    "user2": {"id": "user2", "name": "Bob", "balance": 500},
    "user3": {"id": "user3", "name": "Charlie", "balance": 200},
}

# --- HTML Templates ---
# For simplicity, templates are included as strings.

# Login Page
template_login = """
<!DOCTYPE html>
<html>
<head>
    <title>Login</title>
</head>
<body>
    <h1>Login</h1>
    {% with messages = get_flashed_messages() %}
      {% if messages %}
        <ul style="color: red;">
        {% for message in messages %}
          <li>{{ message }}</li>
        {% endfor %}
        </ul>
      {% endif %}
    {% endwith %}
    <form method="post">
        <label for="user_id">Select User:</label>
        <select name="user_id" id="user_id">
            {% for user in users %}
                <option value="{{ user }}">{{ users[user].name }}</option>
            {% endfor %}
        </select>
        <button type="submit">Login</button>
    </form>
</body>
</html>
"""

# Transfer Initiation Page
template_initiate = """
<!DOCTYPE html>
<html>
<head>
    <title>Fund Transfer</title>
</head>
<body>
    <h1>Welcome, {{ current_user.name }}!</h1>
    <p>Your balance: ${{ current_user.balance }}</p>
    <h2>Initiate a Transfer</h2>
    {% with messages = get_flashed_messages() %}
      {% if messages %}
        <ul style="color: red;">
        {% for message in messages %}
          <li>{{ message }}</li>
        {% endfor %}
        </ul>
      {% endif %}
    {% endwith %}
    <form method="post" action="{{ url_for('initiate_transfer') }}">
        <label for="recipient">Recipient:</label>
        <select name="recipient" id="recipient">
            {% for user_id, user_data in users.items() %}
                {% if user_id != current_user.id %}
                    <option value="{{ user_id }}">{{ user_data.name }}</option>
                {% endif %}
            {% endfor %}
        </select>
        <br><br>
        <label for="amount">Amount:</label>
        <input type="number" name="amount" id="amount" min="1" required>
        <br><br>
        <button type="submit">Review Transfer</button>
    </form>
    <a href="{{ url_for('logout') }}">Logout</a>
</body>
</html>
"""

# Transfer Confirmation Page
template_confirm = """
<!DOCTYPE html>
<html>
<head>
    <title>Confirm Transfer</title>
</head>
<body>
    <h1>Confirm Your Transfer</h1>
    <p>Please review the details below:</p>
    <ul>
        <li><strong>From:</strong> {{ session['transfer_details']['sender'] }}</li>
        <li><strong>To:</strong> {{ session['transfer_details']['recipient'] }}</li>
        <li><strong>Amount:</strong> ${{ session['transfer_details']['amount'] }}</li>
    </ul>
    <form method="post" action="{{ url_for('execute_transfer') }}">
        <button type="submit">Confirm and Send</button>
    </form>
    <a href="{{ url_for('initiate_transfer') }}">Cancel</a>
</body>
</html>
"""

# --- Application Routes ---

@app.route("/", methods=["GET", "POST"])
def login():
    """Handles user login."""
    if request.method == "POST":
        user_id = request.form.get("user_id")
        if user_id in users:
            session["user_id"] = user_id
            return redirect(url_for("initiate_transfer"))
        else:
            flash("Invalid user selected.")
    return render_template_string(template_login, users=users)

@app.route("/logout")
def logout():
    """Logs the user out."""
    session.clear()
    return redirect(url_for("login"))

@app.route("/transfer", methods=["GET", "POST"])
def initiate_transfer():
    """First step of the transfer: specifying recipient and amount."""
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    current_user = users.get(user_id)

    if request.method == "POST":
        recipient_id = request.form.get("recipient")
        try:
            amount = int(request.form.get("amount"))
        except (ValueError, TypeError):
            flash("Invalid amount specified.")
            return redirect(url_for("initiate_transfer"))

        if amount <= 0:
            flash("Transfer amount must be positive.")
            return redirect(url_for("initiate_transfer"))

        if current_user["balance"] < amount:
            flash("Insufficient funds.")
            return redirect(url_for("initiate_transfer"))

        if recipient_id not in users or recipient_id == user_id:
            flash("Invalid recipient.")
            return redirect(url_for("initiate_transfer"))

        # Store transfer details in the session for the next step
        session["transfer_details"] = {
            "sender": current_user["name"],
            "recipient": users[recipient_id]["name"],
            "recipient_id": recipient_id,
            "amount": amount,
            "sender_id": user_id,
        }
        return redirect(url_for("confirm_transfer"))

    return render_template_string(template_initiate, current_user=current_user, users=users)

@app.route("/transfer/confirm", methods=["GET"])
def confirm_transfer():
    """Second step: shows the user a confirmation of the transfer details."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    if "transfer_details" not in session:
        flash("No transfer to confirm. Please start again.")
        return redirect(url_for("initiate_transfer"))

    return render_template_string(template_confirm)

@app.route("/transfer/execute", methods=["POST"])
def execute_transfer():
    """Final step: executes the transfer."""
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("login"))

    transfer_details = session.get("transfer_details")

    # This is where the logic flaw lies.
    # The application checks if transfer_details exist, but not if the user
    # has actually been through the confirmation step.
    if not transfer_details:
        flash("No transfer details found. Please start again.")
        return redirect(url_for("initiate_transfer"))

    sender_id = transfer_details["sender_id"]
    recipient_id = transfer_details["recipient_id"]
    amount = transfer_details["amount"]

    # Final server-side validation of funds before transfer
    if users[sender_id]["balance"] < amount:
        flash("Transaction failed: Insufficient funds.")
        session.pop("transfer_details", None)
        return redirect(url_for("initiate_transfer"))

    # Perform the transfer
    users[sender_id]["balance"] -= amount
    users[recipient_id]["balance"] += amount

    flash(f"Successfully transferred ${amount} to {users[recipient_id]['name']}.")
    session.pop("transfer_details", None)  # Clean up session
    return redirect(url_for("initiate_transfer"))

if __name__ == "__main__":
    app.run(debug=True, port=5000)