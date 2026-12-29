
from flask import Flask, render_template, request, jsonify
from datetime import datetime
import uuid
import re

app = Flask(__name__)

# Temporary ticket storage
tickets = []


@app.route("/")
def home():
    return render_template("index.html")


# Create a new ticket
@app.route("/api/tickets", methods=["POST"])
def create_ticket():
    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "Invalid request data"}), 400

    required_fields = [
        "name", "email", "subject",
        "category", "priority", "description"
    ]

    for field in required_fields:
        if not isinstance(data.get(field), str) or not data[field].strip():
            return jsonify({
                "error": f"{field} is required"
            }), 400

    email = data["email"].strip()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({"error": "Enter a valid email address"}), 400

    if data["priority"] not in ["Low", "Medium", "High"]:
        return jsonify({"error": "Invalid priority"}), 400

    if data["category"] not in [
        "Technical Support", "Account Issue",
        "Hardware Issue", "Other"
    ]:
        return jsonify({"error": "Invalid category"}), 400

    ticket = {
        "ticket_id": str(uuid.uuid4())[:8].upper(),
        "name": data["name"].strip(),
        "email": email,
        "subject": data["subject"].strip(),
        "category": data["category"],
        "priority": data["priority"],
        "description": data["description"].strip(),
        "status": "Open",
        "created_at": datetime.now().strftime("%d-%m-%Y %I:%M %p")
    }

    tickets.append(ticket)

    return jsonify({
        "message": "Ticket created successfully",
        "ticket": ticket
    }), 201


# Retrieve all tickets
@app.route("/api/tickets", methods=["GET"])
def get_tickets():
    return jsonify({
        "total_tickets": len(tickets),
        "tickets": tickets
    }), 200


# Retrieve one ticket by ID
@app.route("/api/tickets/<ticket_id>", methods=["GET"])
def get_ticket(ticket_id):
    for ticket in tickets:
        if ticket["ticket_id"] == ticket_id.upper():
            return jsonify(ticket), 200

    return jsonify({"error": "Ticket not found"}), 404


# Update ticket status
@app.route("/api/tickets/<ticket_id>/status", methods=["PATCH"])
def update_ticket_status(ticket_id):
    data = request.get_json(silent=True)

    if not data or data.get("status") not in [
        "Open", "In Progress", "Resolved"
    ]:
        return jsonify({"error": "Invalid ticket status"}), 400

    for ticket in tickets:
        if ticket["ticket_id"] == ticket_id.upper():
            ticket["status"] = data["status"]

            return jsonify({
                "message": "Ticket status updated",
                "ticket": ticket
            }), 200

    return jsonify({"error": "Ticket not found"}), 404


if __name__ == "__main__":
    app.run(debug=True, port=5000)
