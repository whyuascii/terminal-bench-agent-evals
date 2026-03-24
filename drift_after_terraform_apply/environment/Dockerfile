FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

# Install Python 3.12 and PostgreSQL 16 (pinned via ubuntu:24.04 base image)
RUN apt-get update && \
    apt-get install -y \
      python3 \
      python3-pip \
      python3-venv \
      postgresql \
      postgresql-client \
      sudo \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy all environment files
COPY .env /app/.env
COPY terraform/ /app/terraform/
COPY config/ /app/config/
COPY migrations/ /app/migrations/
COPY services/ /app/services/
COPY scripts/ /app/scripts/
COPY logs/ /app/logs/
COPY requirements.txt /app/requirements.txt

# Install Python dependencies
RUN python3 -m venv /app/venv && \
    /app/venv/bin/pip install --no-cache-dir -r /app/requirements.txt

ENV PATH="/app/venv/bin:$PATH"

# Make scripts executable
RUN chmod +x /app/scripts/*.sh
