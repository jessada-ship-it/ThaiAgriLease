# Use official slim Python base image
FROM python:3.11-slim

# Copy the uv binary from the official image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

# Set environment variables for Python and uv
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy

# Set working directory inside the container
WORKDIR /workspace

# Copy configuration and lock files
COPY pyproject.toml uv.lock ./

# Install dependencies using uv sync (installs into a virtual environment in /workspace/.venv)
RUN uv sync --frozen --no-install-project --no-dev

# Copy application source code and assets
COPY app/ app/
COPY database/ database/
COPY document/ document/
COPY frontend/ frontend/
COPY main.py mcp_server.py agents-cli-manifest.yaml ./

# Perform a final sync to register project packages
RUN uv sync --frozen --no-dev

# Expose the API and Dashboard port
EXPOSE 8000

# Execute the FastAPI server using the virtual environment
CMD ["uv", "run", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
