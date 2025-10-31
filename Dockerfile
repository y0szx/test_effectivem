FROM python:3.13-slim

WORKDIR /app

RUN apt-get update && apt-get install -y build-essential libpq-dev && rm -rf /var/lib/apt/lists/*

COPY ./requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

RUN alembic revision --autogenerate -m "init"

RUN alembic upgrade head

RUN python fill_db.py

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]