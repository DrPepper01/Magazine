# Multi-stage Dockerfile for production-ready Django application with Poetry

# Stage 1: Build stage - install dependencies and build application
FROM python:3.13-slim as builder

# Set environment variables for build
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    POETRY_VERSION=1.8.3 \
    POETRY_HOME="/opt/poetry" \
    POETRY_CACHE_DIR=/tmp/poetry_cache

# Install system dependencies for building Python packages
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    gcc \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN pip install poetry==$POETRY_VERSION

# Configure Poetry: Don't create virtual environment, install to system
ENV POETRY_VENV_IN_PROJECT=0 \
    POETRY_CACHE_DIR=/tmp/poetry_cache

# Copy Poetry configuration files
COPY pyproject.toml poetry.lock* ./

# Install Python dependencies to system
RUN poetry config virtualenvs.create false \
    && poetry install --only=main --no-interaction --no-ansi \
    && rm -rf /tmp/poetry_cache

# Stage 2: Production stage - minimal runtime image
FROM python:3.13-slim as production

# Set environment variables for production
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/usr/local/bin:$PATH" \
    DJANGO_SETTINGS_MODULE=config.settings.prod

# Install only runtime system dependencies
RUN apt-get update && apt-get install -y \
    libpq5 \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy Python dependencies from builder stage (Poetry installs to system)
COPY --from=builder /usr/local/lib/python3.13/site-packages /usr/local/lib/python3.13/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Create non-root user for running the application
RUN useradd --create-home --shell /bin/bash app

# Create necessary directories
RUN mkdir -p /app/staticfiles /app/media /app/logs \
    && chown -R app:app /app

# Switch to non-root user
USER app
WORKDIR /app

# Copy application code
COPY --chown=app:app . .

# Collect static files (if needed)
RUN python manage.py collectstatic --noinput --settings=config.settings.prod || true

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/api/docs/ || exit 1

# Expose port
EXPOSE 8000

# Use gunicorn for production server
CMD ["gunicorn", \
     "--config", "gunicorn.conf.py", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "4", \
     "--worker-class", "sync", \
     "--worker-connections", "1000", \
     "--max-requests", "1000", \
     "--max-requests-jitter", "100", \
     "--timeout", "30", \
     "--keep-alive", "5", \
     "--log-level", "info", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "--capture-output", \
     "config.wsgi:application"]
