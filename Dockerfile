FROM python:3.11-slim-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends openjdk-17-jre-headless && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements_versiones_probadas.txt .
RUN pip install --no-cache-dir -r requirements_versiones_probadas.txt
COPY . .
ENV SPARK_LOCAL_IP=127.0.0.1
EXPOSE 8501
CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0"]
