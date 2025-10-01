"""
Gunicorn configuration for production Django application.
Оптимизировано для работы в Docker контейнере с JSON логированием.
"""
import multiprocessing
import os
from decouple import config

# Server socket
bind = "0.0.0.0:8000"
backlog = 2048

# Worker processes
workers = config('GUNICORN_WORKERS', default=multiprocessing.cpu_count() * 2 + 1, cast=int)
worker_class = "sync"
worker_connections = config('GUNICORN_WORKER_CONNECTIONS', default=1000, cast=int)
max_requests = config('GUNICORN_MAX_REQUESTS', default=1000, cast=int)
max_requests_jitter = config('GUNICORN_MAX_REQUESTS_JITTER', default=100, cast=int)
timeout = config('GUNICORN_TIMEOUT', default=30, cast=int)
keepalive = config('GUNICORN_KEEPALIVE', default=5, cast=int)

# Restart workers after this many requests, with up to jitter additional requests
preload_app = True

# Logging
loglevel = config('GUNICORN_LOG_LEVEL', default='info')
accesslog = '-'  # stdout
errorlog = '-'   # stderr
capture_output = True

# Access log format (JSON-compatible)
access_log_format = '{"remote_ip":"%(h)s","request_id":"%({X-Request-Id}i)s","response_code":"%(s)s","request_method":"%(m)s","request_path":"%(U)s","request_query":"%(q)s","request_length":"%(B)s","request_time":"%(D)s","user_agent":"%(a)s","timestamp":"%(t)s"}'

# Process naming
proc_name = 'calliope_api'

# Server mechanics
daemon = False
pidfile = None
user = None
group = None
tmp_upload_dir = None

# SSL (if needed)
keyfile = config('SSL_KEYFILE', default=None)
certfile = config('SSL_CERTFILE', default=None)

# Worker process lifecycle
def when_ready(server):
    """Called just after the server is started."""
    server.log.info("Calliope API server is ready. Listening on: %s", bind)

def worker_int(worker):
    """Called when a worker receives the SIGINT or SIGQUIT signal."""
    worker.log.info("Worker received SIGINT or SIGQUIT. Shutting down gracefully.")

def pre_fork(server, worker):
    """Called just before a worker is forked."""
    server.log.info("Worker spawned (pid: %s)", worker.pid)

def post_fork(server, worker):
    """Called just after a worker has been forked."""
    server.log.info("Worker spawned (pid: %s)", worker.pid)

def worker_abort(worker):
    """Called when a worker receives the SIGTERM signal."""
    worker.log.info("Worker received SIGTERM. Shutting down.")

# Environment variables validation
required_env_vars = [
    'SECRET_KEY',
    'DB_NAME', 
    'DB_USER',
    'DB_PASSWORD'
]

missing_vars = [var for var in required_env_vars if not config(var, default=None)]
if missing_vars:
    raise RuntimeError(f"Missing required environment variables: {', '.join(missing_vars)}")
