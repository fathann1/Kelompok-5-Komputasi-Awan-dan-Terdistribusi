FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ ./src/

# -u agar print langsung muncul di log container (tanpa buffering)
CMD ["python", "-u", "src/order_simulator.py"]
