ARG PYTHON=3.10
FROM python:${PYTHON}-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
COPY . /repository
WORKDIR /repository
ENV FUSITASK_E2E_REPORTS=/reports
CMD ["python", "-m", "unittest", "discover", "-s", "e2e", "-v"]
