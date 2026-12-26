FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY web/requirements.txt web/
RUN pip install --no-cache-dir -r web/requirements.txt
COPY tools/apa7check.py tools/docxcheck.py tools/
COPY web/ web/
RUN useradd -m checker
USER checker
ENV PORT=10000
# one worker: the keep-awake thread must run once
CMD gunicorn --chdir web -w 1 --threads 4 -t 180 -b 0.0.0.0:$PORT app:app
