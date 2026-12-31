FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY mcp/ mcp/
COPY seed_db.py .

RUN python seed_db.py

EXPOSE 8000

CMD ["uvicorn", "mcp.server:app", "--host", "0.0.0.0", "--port", "8000"]
