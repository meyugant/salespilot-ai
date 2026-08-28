# Backend Dockerfile - builds the FastAPI app into a container.
#
# Plain Python image, no build stages needed - our dependencies (see
# requirements.txt) are all pure-Python or ship prebuilt wheels, so
# there's nothing to compile that would justify a multi-stage build.

FROM python:3.12-slim

WORKDIR /app

# Install dependencies first (before copying the rest of the code) so
# Docker can cache this layer - it only re-runs pip install when
# requirements.txt actually changes, not on every code edit.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Now copy the actual application code.
COPY app ./app

EXPOSE 8000

# Runs the app the same way it's run locally (uvicorn), just without
# --reload since that's a development-only convenience.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
