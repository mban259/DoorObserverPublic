"""Receive door open/close events from a sensor device and store them.

The device (e.g. an M5StickC with a door sensor) POSTs the plain text
"OPEN" or "CLOSE" to /insert with a shared secret in the Authorization
header. Events are appended to MySQL with a UTC timestamp.
"""

import hmac
import os
from datetime import datetime, timezone

import mysql.connector
from flask import Flask, request

app = Flask(__name__)

DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_PASSWORD = os.environ["DB_PASSWORD"]
SECRET_TOKEN = os.environ["SECRET_TOKEN"]


@app.route("/insert", methods=["POST"])
def insert():
    token = request.headers.get("Authorization", "")
    if not hmac.compare_digest(token, SECRET_TOKEN):
        return {"result": "Unauthorized"}, 401

    state = request.data.decode(errors="replace").strip()
    if state not in ("OPEN", "CLOSE"):
        return {"result": "Please send OPEN or CLOSE"}, 400

    insert_to_sql(state)
    return {"result": "OK"}


def insert_to_sql(state):
    """Insert (current UTC time, state) into door_log."""
    conn = None
    cursor = None
    try:
        conn = mysql.connector.connect(
            user="inserter",
            password=DB_PASSWORD,
            host=DB_HOST,
            database="observer_database",
            port=DB_PORT,
        )
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO door_log (timestamp, status) VALUES (%s, %s)",
            (datetime.now(tz=timezone.utc), state),
        )
        conn.commit()
    except mysql.connector.Error as e:
        print(e, flush=True)
        raise
    finally:
        if cursor is not None:
            cursor.close()
        if conn is not None:
            conn.close()


if __name__ == "__main__":
    # Seed a CLOSE record so the notifier always has a latest row to read.
    insert_to_sql("CLOSE")
    app.run(host="0.0.0.0", port=5000)
