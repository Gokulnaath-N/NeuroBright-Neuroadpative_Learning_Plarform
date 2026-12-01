FROM python:3.11-slim

WORKDIR /app

# Install system dependencies for scientific Python packages and healthcheck
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy ML service source code
COPY . .

# Ensure runtime directories exist
RUN mkdir -p data/raw data/processed data/external models/saved logs

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
