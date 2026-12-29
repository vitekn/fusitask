# The recorder for the terminal guides. Build it from the repository root.
FROM ghcr.io/charmbracelet/vhs:v2.0.1
RUN apt-get update && apt-get install -y --no-install-recommends git nano python3 && rm -rf /var/lib/apt/lists/*
COPY product /product
COPY guides/setup.sh /setup.sh
RUN mkdir -m 777 /home/ana
ENV HOME=/home/ana LANG=C.UTF-8 PYTHONDONTWRITEBYTECODE=1
