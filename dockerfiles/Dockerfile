FROM docker.arvancloud.ir/python:3.13-alpine

RUN ALPINE_VERSION=$(cat /etc/alpine-release | cut -d'.' -f1-2) && \
echo "https://linux-mirror.liara.ir/repository/alpine/v${ALPINE_VERSION}/main" > /etc/apk/repositories && \
echo "https://linux-mirror.liara.ir/repository/alpine/v${ALPINE_VERSION}/community" >> /etc/apk/repositories


RUN apk add --no-cache \
    ffmpeg \
    tzdata

RUN adduser -D -u 1000 -s /sbin/nologin processor

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
RUN chown -R processor:processor /app

RUN setcap -r /usr/bin/ffmpeg 2>/dev/null || true

USER processor

CMD [ "fastapi", "dev" , "--host", "0.0.0.0", "--reload" ]