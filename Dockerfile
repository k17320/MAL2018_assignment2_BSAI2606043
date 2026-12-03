# ProfileService API image
# python 3.11 on Debian 12 (bookworm)
FROM python:3.11-slim-bookworm

# Install the Microsoft ODBC driver 18, so pyodbc can talk to SQL Server
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl gnupg ca-certificates unixodbc \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list -o /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && apt-get purge -y curl gnupg \
    && apt-get autoremove -y \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install the Python libraries first (Docker keeps this step if requirements.txt does not change)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the code (and the sql/ folder, used to set up the database)
COPY . .

EXPOSE 5000

# 1. set up the database (only the first time)  2. start the API
CMD ["sh", "-c", "python init_db.py && python app3.py"]