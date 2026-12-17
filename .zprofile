typeset -U path PATH
path=("$HOME/dotfiles/bin" "$HOME/.local/bin" "$HOME/.local/opt/lima/bin" "$HOME/bin" $path)
export EDITOR="${EDITOR:-vim}"
export VISUAL="${VISUAL:-$EDITOR}"
export GLAMOUR_STYLE="${GLAMOUR_STYLE:-light}"

# The private submodule's own, as .profile does on Linux: its scripts on PATH and the
# tools it activates. Keys and tokens are not there; they live in the password store.
[ -f "$HOME/dotfiles/private/.profile" ] && . "$HOME/dotfiles/private/.profile"
