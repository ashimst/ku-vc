# One small image for every KU-VC Python service (ku-auth, admin-portal, verifier-pages).
# Only dependencies are baked in; source code is bind-mounted by docker-compose.yml,
# so editing Python/templates needs a container restart, not a rebuild.
# Apache 2.0 License.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PYTHONPATH=/app
WORKDIR /app
COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
 && useradd --uid 10001 --no-create-home kuvc
USER kuvc
