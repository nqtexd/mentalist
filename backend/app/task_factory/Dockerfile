FROM python:3.12-slim
WORKDIR /workspace
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
ADD source.tar.gz /workspace/
RUN pip install --no-cache-dir pytest==8.4.2 flit_core==3.12.0 && pip install --no-build-isolation --no-deps -e .
ENV PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
