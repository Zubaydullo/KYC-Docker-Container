FROM python:3.11-alpine

# install required system packages
RUN apk add --no-cache openssl bash coreutils

WORKDIR /app

# copy product/service
COPY product-service /app/product-service

# generate binary hash INSIDE the container (important!)
RUN sha256sum /app/product-service | awk '{print $1}' > /app/product.sha256

# copy metadata
COPY public_key.pem /app/public_key.pem

# copy agent and scripts
COPY license_agent.py /app/license_agent.py
COPY entrypoint.sh /app/entrypoint.sh
COPY runtime-checker.sh /app/runtime-checker.sh

# encrypted secrets
COPY secrets.enc /app/secrets.enc

# permissions
RUN chmod +x /app/product-service /app/license_agent.py /app/entrypoint.sh /app/runtime-checker.sh \
    && chmod 400 /app/public_key.pem /app/product.sha256 /app/secrets.enc

# python dependencies
RUN pip install --no-cache-dir cryptography

ENTRYPOINT ["/app/entrypoint.sh"]
