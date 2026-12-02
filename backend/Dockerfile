FROM python:3.10-slim

RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core \\\n    && rm -rf /var/lib/apt/lists/* \\\n    && useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH"

WORKDIR /app

COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY --chown=user . .

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
