FROM python:3.12-slim
RUN pip install --no-cache-dir uv && useradd -m -u 1000 app
WORKDIR /app
COPY --chown=app . .
USER app
RUN uv sync --frozen --no-dev --extra hosted && uv run --no-sync python -c "from shield.portable import CpuTranscriber; CpuTranscriber()"
ENV SHIELD_PORT=7860
EXPOSE 7860
CMD ["uv", "run", "--no-sync", "shield-hosted"]
