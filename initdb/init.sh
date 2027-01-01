#!/bin/sh
# Runs once, when the MySQL data volume is first initialized.
# Passwords come from the environment; use long random values without quotes.
set -eu

mysql -uroot -p"$MYSQL_ROOT_PASSWORD" <<SQL
CREATE DATABASE IF NOT EXISTS observer_database;

CREATE TABLE IF NOT EXISTS observer_database.door_log (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    timestamp DATETIME NOT NULL,
    status ENUM ('OPEN', 'CLOSE') NOT NULL
);

CREATE USER IF NOT EXISTS 'inserter'@'%' IDENTIFIED BY '${INSERTER_DB_PASSWORD}';
CREATE USER IF NOT EXISTS 'notifier'@'%' IDENTIFIED BY '${NOTIFIER_DB_PASSWORD}';

-- Least privilege: the sensor endpoint can only append, notifiers can only read.
GRANT INSERT ON observer_database.door_log TO 'inserter'@'%';
GRANT SELECT ON observer_database.door_log TO 'notifier'@'%';

FLUSH PRIVILEGES;
SQL
