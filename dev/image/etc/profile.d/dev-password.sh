# The image stamps the initial shadow file. passwd replaces it after a change.
if [ -t 1 ] && [ "$(id -u)" -ne 0 ] &&
    [ "$(stat -c '%Y' /etc/shadow)" = "$(cat /etc/dotfiles-initial-password)" ]; then
    printf 'Temporary password: change-me. Run: doas passwd %s\n' "$(id -un)"
fi
