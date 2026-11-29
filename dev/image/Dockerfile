FROM alpine:latest

ARG USERNAME=danil
ARG UID=501
ARG GID=20

ENV LANG=C.UTF-8 DOTFILES_DEV_ENV=1

RUN set -eu; \
    if ! grep -Eq '^[^#].*/community/?[[:space:]]*$' /etc/apk/repositories; then \
        sed -n 's|/main$|/community|p' /etc/apk/repositories > /tmp/community; \
        test -s /tmp/community; \
        cat /tmp/community >> /etc/apk/repositories; \
        rm /tmp/community; \
    fi; \
    apk add --no-cache openrc doas openssh-client bash git curl libgcc libstdc++ ripgrep procps-ng bubblewrap; \
    group=$(awk -F: -v gid="$GID" '$3 == gid { print $1; exit }' /etc/group); \
    if [ -z "$group" ]; then addgroup -g "$GID" "$USERNAME"; group=$USERNAME; fi; \
    adduser -D -u "$UID" -G "$group" -s /bin/bash "$USERNAME"; \
    echo "$USERNAME:change-me" | chpasswd; \
    install -d -m 755 /etc/doas.d; \
    printf 'permit persist %s\n' "$UID" > /etc/doas.d/10-dotfiles.conf; \
    chmod 600 /etc/doas.d/10-dotfiles.conf; \
    touch -t 200001010000 /etc/shadow; \
    stat -c '%Y' /etc/shadow > /etc/dotfiles-initial-password

COPY etc/inittab /etc/inittab
COPY etc/profile.d/dev-password.sh /etc/profile.d/dev-password.sh
WORKDIR /home/${USERNAME}
CMD ["/sbin/init"]
