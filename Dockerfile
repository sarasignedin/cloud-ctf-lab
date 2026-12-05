# The mini-cloud server. Tiny, stdlib-only, no pip install.
FROM python:3.12-slim

WORKDIR /app
COPY cloud-sim/server.py /app/cloud-sim/server.py

# state.json and the logs/ dir are mounted in by docker-compose so the host
# (where you build the binary and run the hunts) can see them too.
ENV PORT=8099 \
    LAB_STATE=/app/cloud-sim/state.json \
    LAB_LOG=/app/logs/cloudtrail.ndjson

EXPOSE 8099
HEALTHCHECK --interval=5s --timeout=3s --retries=5 \
  CMD python3 -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8099/healthz').status==200 else 1)"

CMD ["python3", "cloud-sim/server.py"]
