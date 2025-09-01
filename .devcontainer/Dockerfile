FROM python:3.12-slim

# Set environment variables for non-interactive apt-get operations
ENV DEBIAN_FRONTEND=noninteractive

# NVM directory
ENV NVM_DIR=/usr/local/nvm

# Don't autocompile python
ENV PYTHONDONTWRITEBYTECODE=1

# set UV_LINK_MODE to copy as the venv will be a bind mount
ENV UV_LINK_MODE=copy

# upgrade packages
RUN apt-get update && apt-get upgrade -y

# install more packages
RUN apt-get install -y --no-install-recommends \
    bash-completion \
    curl \
    git \
    less \
    procps \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

# non-debian packages
ARG NVM_VERSION=0.40.3
ARG UV_VERSION=0.8.14

# nvm
RUN mkdir -p $NVM_DIR \
  && curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v${NVM_VERSION}/install.sh | bash \
  && . $NVM_DIR/nvm.sh \
  && nvm install 22 \
  && corepack enable \
  && nvm cache clear

# uv
RUN curl -sLS https://github.com/astral-sh/uv/releases/download/0.7.12/uv-x86_64-unknown-linux-gnu.tar.gz \
    | tar xz -C /opt \
  && ln -s /opt/uv-x86_64-unknown-linux-gnu/* /usr/local/bin

CMD ["/bin/bash"]
