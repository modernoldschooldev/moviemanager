FROM python:3.12-alpine AS build

ENV PYTHONDONTWRITEBYTECODE=1

WORKDIR /app
COPY . .

RUN python3 -m pip install --no-cache-dir 'uv<=0.8.14'
RUN uv build

FROM python:3.12-alpine

COPY --from=build /app/dist/*.whl /tmp
RUN python3 -m pip install /tmp/*.whl \
    && rm -f /tmp/*.whl
