FROM node:26-trixie-slim

ENV DEBIAN_FRONTEND=noninteractive \
    UV_LINK_MODE=copy \
    UV_PYTHON_INSTALL_DIR=/opt/uv/python \
    UV_PYTHON_BIN_DIR=/usr/local/bin \
    UV_TOOL_DIR=/opt/uv/tools \
    UV_TOOL_BIN_DIR=/usr/local/bin

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
    bash-completion \
    ca-certificates \
    curl \
    locales \
    git \
    && rm -rf /var/lib/apt/lists/* \
    && echo "en_US.UTF-8 UTF-8" > /etc/locale.gen \
    && locale-gen

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/
RUN uv python install 3.14

RUN cat <<'EOF' >> /root/.bashrc
. /etc/bash_completion

__git_branch() {
  local branch
  branch=$(git symbolic-ref --quiet --short HEAD 2>/dev/null || git rev-parse --short HEAD 2>/dev/null) || return
  printf ' (%s)' "$branch"
}

__set_ps1() {
  local exit_code=$?
  local reset='\[\e[0m\]'
  local red='\[\e[1;31m\]'
  local cyan='\[\e[1;36m\]'
  local yellow='\[\e[1;33m\]'
  local err_prefix=""

  if [ "$exit_code" -ne 0 ]; then
    err_prefix="${red}[${exit_code}]${reset} "
  fi

  PS1="${err_prefix}${cyan}\w${yellow}\$(__git_branch)${reset} \$ "
}

PROMPT_COMMAND=__set_ps1
EOF

WORKDIR /workspace
