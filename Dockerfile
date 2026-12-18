FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends liblz4-1 libzstd1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir .
CMD ["python", "-m", "unittest", "discover", "-s", "tests", "-v"]
