# crateguard as a web service for ChatGPT and other online AI apps.
# The plugin will be at https://<your-host>/mcp
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir .
ENV CRATEGUARD_CACHE=/tmp/crateguard-cache
CMD crateguard-mcp --http --port ${PORT:-8000}
