"""Legacy notifier using LINE Notify.

Kept for reference; the LINE Messaging API version in
MessagingAPINotifier/ is the one used in operation. Logic is the same:
alert when the latest door event is older than the threshold.
"""

import os
import time
from datetime import datetime, timedelta, timezone

import mysql.connector
import requests
from mysql.connector import Error

DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_PASSWORD = os.environ["DB_PASSWORD"]
LINE_NOTIFY_TOKEN = os.environ["LINE_NOTIFY_TOKEN"]
OPEN_DELTA = timedelta(hours=float(os.environ.get("OPEN_ALERT_HOURS", "12")))
CLOSE_DELTA = timedelta(hours=float(os.environ.get("CLOSE_ALERT_HOURS", "12")))
CHECK_INTERVAL_SECONDS = int(os.environ.get("CHECK_INTERVAL_SECONDS", "3600"))


def get_timestamp_and_status():
    con = None
    cursor = None
    try:
        con = mysql.connector.connect(
            host=DB_HOST,
            port=DB_PORT,
            password=DB_PASSWORD,
            database="observer_database",
            user="notifier",
        )
        cursor = con.cursor()
        cursor.execute(
            "SELECT timestamp, status FROM door_log "
            "ORDER BY timestamp DESC LIMIT 1"
        )
        result = cursor.fetchone()
        if result is None:
            return None
        return result[0].replace(tzinfo=timezone.utc), result[1]
    except Error as e:
        print(e, flush=True)
        return None
    finally:
        if cursor is not None:
            cursor.close()
        if con is not None and con.is_connected():
            con.close()


def send_line_notification(message):
    url = "https://notify-api.line.me/api/notify"
    headers = {"Authorization": f"Bearer {LINE_NOTIFY_TOKEN}"}
    response = requests.post(
        url, headers=headers, data={"message": message}, timeout=10
    )
    return response.status_code


def main():
    print(f"Connecting to {DB_HOST}", flush=True)
    while get_timestamp_and_status() is None:
        print("wait", flush=True)
        time.sleep(10)
    print("ok", flush=True)

    while True:
        latest = get_timestamp_and_status()
        if latest is not None:
            last_time, status = latest
            dt_now = datetime.now(timezone.utc)
            print(last_time, dt_now, flush=True)
            if status == "OPEN" and (dt_now - last_time) > OPEN_DELTA:
                send_line_notification("冷蔵庫の扉が長時間開けっ放しになっています")
            elif status == "CLOSE" and (dt_now - last_time) > CLOSE_DELTA:
                send_line_notification("冷蔵庫の扉が長時間閉めっぱなしになっています")
        time.sleep(CHECK_INTERVAL_SECONDS)


if __name__ == "__main__":
    main()
