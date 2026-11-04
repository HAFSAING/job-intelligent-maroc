FROM apache/airflow:2.10.3-python3.11

USER root

# Installer Chrome + dépendances système
RUN apt-get update && apt-get install -y \
    wget curl gnupg unzip \
    fonts-liberation libappindicator3-1 libasound2 libatk-bridge2.0-0 \
    libatk1.0-0 libcups2 libdbus-1-3 libgdk-pixbuf2.0-0 libnspr4 \
    libnss3 libx11-xcb1 libxcomposite1 libxdamage1 libxrandr2 \
    xdg-utils libgbm1 libxkbcommon0 \
    && wget -q -O - https://dl.google.com/linux/linux_signing_key.pub | apt-key add - \
    && echo "deb [arch=amd64] http://dl.google.com/linux/chrome/deb/ stable main" > /etc/apt/sources.list.d/google-chrome.list \
    && apt-get update && apt-get install -y google-chrome-stable \
    && apt-get clean && rm -rf /var/lib/apt/lists/*

USER airflow

# Installer les dépendances Python des scrapers
RUN pip install --no-cache-dir \
    psycopg2-binary \
    sqlalchemy \
    python-dotenv \
    requests \
    beautifulsoup4 \
    selenium \
    undetected-chromedriver \
    pandas \
    lxml \
    dbt-postgres==1.8.0