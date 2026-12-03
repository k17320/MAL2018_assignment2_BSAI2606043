import glob
import os
import re
import sys
import time

import pyodbc

# Runs when the Docker container starts, BEFORE the API.
# 1. waits until SQL Server is ready
# 2. creates the database if it does not exist
# 3. runs the three SQL scripts in the sql/ folder (CW2_01, CW2_02, CW2_03)
# If the database is already set up, it does nothing.

DRIVER = os.environ.get("DB_DRIVER", "ODBC Driver 17 for SQL Server")
SERVER = os.environ.get("DB_SERVER", "localhost")
TARGET = os.environ.get("DB_NAME", "TrailAppDB4")
USER = os.environ.get("DB_USER")
PASSWORD = os.environ.get("DB_PASSWORD", "")


# Connect to the master database (the target database may not exist yet)
def connect():
    connection_string = (
        "DRIVER={" + DRIVER + "};"
        "SERVER=" + SERVER + ";"
        "DATABASE=master;"
    )
    if USER:
        connection_string += (
            "UID=" + USER + ";"
            "PWD={" + PASSWORD + "};"
            "TrustServerCertificate=yes;"
        )
    else:
        connection_string += "Trusted_Connection=yes;"

    # autocommit is needed because CREATE DATABASE cannot run inside a transaction
    return pyodbc.connect(connection_string, autocommit=True, timeout=5)


# SQL Server needs some time to start, so keep trying
def wait_for_server():
    for attempt in range(1, 91):
        try:
            return connect()
        except pyodbc.Error:
            print("Waiting for SQL Server... (" + str(attempt) + ")", flush=True)
            time.sleep(2)
    print("SQL Server did not start in time.", flush=True)
    sys.exit(1)


# Read a .sql file (copes with the different formats SSMS can save)
def read_sql_file(path):
    with open(path, "rb") as file:
        raw = file.read()

    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1252")


# Run one script. GO is not SQL: it only separates batches, so we split on it.
def run_script(cursor, path):
    print("Running " + os.path.basename(path), flush=True)
    text = read_sql_file(path)
    batches = re.split(r"^\s*GO\s*$", text, flags=re.IGNORECASE | re.MULTILINE)

    for batch in batches:
        if batch.strip() == "":
            continue
        cursor.execute(batch)
        while cursor.nextset():            # go through every result so later errors show up
            pass


def main():
    connection = wait_for_server()
    cursor = connection.cursor()

    cursor.execute("SELECT DB_ID(?)", TARGET)
    database_exists = cursor.fetchone()[0] is not None

    if database_exists:
        cursor.execute("USE [" + TARGET + "]")
        cursor.execute("SELECT OBJECT_ID('CW2.UserProfile')")
        if cursor.fetchone()[0] is not None:
            print("Database " + TARGET + " is already set up.", flush=True)
            connection.close()
            return
    else:
        print("Creating database " + TARGET, flush=True)
        cursor.execute("CREATE DATABASE [" + TARGET + "]")

    scripts = sorted(glob.glob(os.path.join("sql", "CW2_0*.sql")))
    if len(scripts) == 0:
        print("No SQL scripts found in the sql folder.", flush=True)
        sys.exit(1)

    for path in scripts:
        run_script(cursor, path)

    print("Database " + TARGET + " is ready.", flush=True)
    connection.close()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("DATABASE SETUP FAILED:", e, flush=True)
        sys.exit(1)