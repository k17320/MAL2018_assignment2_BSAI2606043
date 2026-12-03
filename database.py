import os
import pyodbc


# Database connection.
#
# The settings are read from environment variables, so no password is ever
# written inside the code. If a variable is not set, a default is used, and
# the defaults are the same settings used when working on your own computer
# (localhost + Windows authentication).
#
#   DB_SERVER    default: localhost
#   DB_NAME      default: TrailAppDB4
#   DB_DRIVER    default: ODBC Driver 17 for SQL Server
#   DB_USER      default: not set  -> Windows authentication is used
#   DB_PASSWORD  default: not set  (only used together with DB_USER)
def get_connection():
    driver = os.environ.get("DB_DRIVER", "ODBC Driver 17 for SQL Server")
    server = os.environ.get("DB_SERVER", "localhost")
    database = os.environ.get("DB_NAME", "TrailAppDB4")
    user = os.environ.get("DB_USER")
    password = os.environ.get("DB_PASSWORD", "")

    connection_string = (
        "DRIVER={" + driver + "};"
        "SERVER=" + server + ";"
        "DATABASE=" + database + ";"
    )

    if user:
        # SQL Server login (used inside Docker)
        connection_string += (
            "UID=" + user + ";"
            "PWD={" + password + "};"
            "TrustServerCertificate=yes;"
        )
    else:
        # Windows authentication (used on your own computer)
        connection_string += "Trusted_Connection=yes;"

    return pyodbc.connect(connection_string)