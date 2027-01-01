"""Optional Discord notifier.

Same threshold logic as the LINE notifiers, but alerts are posted to a
Discord channel with a role mention. Channel/role/guild IDs and the bot
token come from the environment.
"""

import os
from datetime import datetime, timedelta, timezone

import mysql.connector
from discord import Client, Intents
from discord.ext import tasks
from mysql.connector import Error

DB_HOST = os.environ.get("DB_HOST", "db")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
DB_PASSWORD = os.environ["DB_PASSWORD"]
DISCORD_TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])
ROLE_ID = int(os.environ["DISCORD_ROLE_ID"])
GUILD_ID = int(os.environ["DISCORD_GUILD_ID"])
OPEN_DELTA = timedelta(hours=float(os.environ.get("OPEN_ALERT_HOURS", "12")))
CLOSE_DELTA = timedelta(hours=float(os.environ.get("CLOSE_ALERT_HOURS", "12")))
CHECK_INTERVAL_HOURS = float(os.environ.get("CHECK_INTERVAL_HOURS", "1"))


def get_timestamp_and_status():
    """Return (timestamp, status) of the latest door_log row, or None."""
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


class MyClient(Client):
    def __init__(self, intents: Intents):
        super().__init__(intents=intents)
        self.channel = None
        self.guild = None
        self.role = None

    async def on_ready(self):
        print(f"login: {self.user.name} {self.user.id}", flush=True)
        self.channel = self.get_channel(CHANNEL_ID)
        self.guild = self.get_guild(GUILD_ID)
        self.role = self.guild.get_role(ROLE_ID) if self.guild else None
        self.check_door.start()

    @tasks.loop(hours=CHECK_INTERVAL_HOURS)
    async def check_door(self):
        latest = get_timestamp_and_status()
        if latest is None or self.channel is None:
            return
        last_time, status = latest
        dt_now = datetime.now(timezone.utc)
        print(last_time, dt_now, flush=True)
        mention = self.role.mention if self.role else ""
        if status == "OPEN" and (dt_now - last_time) > OPEN_DELTA:
            await self.channel.send(
                f"{mention} 冷蔵庫の扉が長時間開けっ放しになっています"
            )
        elif status == "CLOSE" and (dt_now - last_time) > CLOSE_DELTA:
            await self.channel.send(
                f"{mention} 冷蔵庫の扉が長時間閉めっぱなしになっています"
            )


def main():
    intents = Intents.default()
    intents.message_content = True
    client = MyClient(intents=intents)
    client.run(DISCORD_TOKEN)


if __name__ == "__main__":
    main()
