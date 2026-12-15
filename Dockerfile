FROM python:3.12-slim
WORKDIR /opt/april
COPY requirements.lock .
RUN --mount=type=secret,id=trust,target=/tmp/ca.pem PIP_CERT="$(if test -f /tmp/ca.pem; then echo /tmp/ca.pem; else echo /etc/ssl/certs/ca-certificates.crt; fi)" pip install --no-cache-dir -r requirements.lock
COPY --chown=65534:65534 april/ april/
ENV HOME=/tmp
USER 65534
CMD ["python","-m","april.server"]
