# Runs the tests in a closed box: docker build -t injectlab . && docker run --rm --network none injectlab
FROM ghcr.io/astral-sh/uv:0.10.10-python3.12-bookworm-slim
WORKDIR /app
COPY pyproject.toml uv.lock LICENSE ./
COPY src ./src
COPY tests ./tests
COPY results ./results
RUN uv sync --frozen
ENV INJECTLAB_CONTAINER=1 UV_OFFLINE=1
CMD ["uv", "run", "--no-sync", "pytest", "-q", "-p", "no:cacheprovider"]
