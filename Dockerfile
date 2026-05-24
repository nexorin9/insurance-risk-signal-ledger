# 构建：docker build -t insurance-risk-signal-ledger .
# 运行：docker run --rm -v $(pwd)/data:/app/data insurance-risk-signal-ledger --orders data/his_orders_sample.csv --rules data/insurance_rules_sample.json

FROM python:3.10-alpine

# 安装运行时依赖（Alpine 需要先更新包索引）
RUN apk add --no-cache --virtual .build-deps \
        gcc \
        musl-dev \
        libffi-dev \
        openssl-dev \
    && apk add --no-cache \
        libffi \
        openssl \
    && pip install --no-cache-dir -U pip setuptools wheel \
    && pip install --no-cache-dir \
        pydantic \
        click \
        rich \
        fastapi \
        uvicorn \
        pyyaml \
    && apk del --virtual .build-deps

WORKDIR /app

# 复制项目文件（不包括 .dockerignore 中的文件）
COPY . /app/

# 创建非 root 用户（安全加固）
RUN adduser -D -u 10001 -s /bin/sh appuser \
    && chown -R appuser:appuser /app
USER appuser

# 默认入口：CLI 帮助信息
ENTRYPOINT ["python", "-m", "src.cli"]
CMD ["--help"]