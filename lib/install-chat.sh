# telega (Telegram) and loop (Loop, Mattermost) for the terminal, ours:
# github.com/danilrwx/telega and github.com/danilrwx/loop-tui. The latest release, and
# only where there is none yet: from then on they update themselves.
# shellcheck shell=sh

# latest_release REPOSITORY PROGRAM...: the programs from the latest release archive
# into ~/.local/bin. The checksum is the release's own, so it tells a broken download,
# not a replaced one.
latest_release() (
  chat_repo=$1
  shift
  [ ! -x "$HOME/.local/bin/$1" ] || return 0

  case $(uname -s) in
    Linux) chat_os=linux ;;
    Darwin) chat_os=darwin ;;
    OpenBSD) chat_os=openbsd ;;
    *) log "$chat_repo: no release for $(uname -s)"; return 1 ;;
  esac
  case $(uname -m) in
    x86_64|amd64) chat_arch=amd64 ;;
    aarch64|arm64) chat_arch=arm64 ;;
    armv7*) chat_arch=armv7 ;;
    *) log "$chat_repo: no release for $(uname -m)"; return 1 ;;
  esac
  chat_name=${chat_repo}_${chat_os}_$chat_arch.tar.gz
  chat_url=https://github.com/danilrwx/$chat_repo/releases/latest/download

  mkdir -p "$HOME/.local/bin" || return
  chat_tmp=$(mktemp -d "$HOME/.local/bin/.$chat_repo.XXXXXXXX") || return
  trap 'rm -rf "$chat_tmp"' 0
  chat_sha=$(curl -fsSL --retry 3 --retry-delay 2 "$chat_url/SHA256SUMS" |
    awk -v name="$chat_name" '$2 == name { print $1 }') || return
  fetch "$chat_url/$chat_name" "$chat_tmp/$chat_name" "$chat_sha" &&
    unpack "$chat_tmp/$chat_name" "$chat_tmp/out" || return
  for chat_program do
    [ -f "$chat_tmp/out/$chat_program" ] || { log "$chat_name: no $chat_program in it"; return 1; }
    chmod 755 "$chat_tmp/out/$chat_program" && mv -f "$chat_tmp/out/$chat_program" "$HOME/.local/bin/$chat_program" || return
  done
)

# Telegram signs in by a QR code and keeps its session on the disk of the machine.
install_telega() { latest_release telega telega; }

# Loop takes its server and token from the environment, so it works in a box too.
install_loop() { latest_release loop-tui loop loopd; }

# Mentions and replies as notifications while the interface is closed: loopd as a
# service of the user, on the desktop and in the development VM alike. loop writes the
# unit itself, and keeps it up with its updates, so only where there is none yet. The
# service signs in with the session "loop --login" saved.
#
# It tells with notify-send, and in the VM that is the one box brings, in ~/.local/bin,
# where a service of systemd does not look by itself: hence the PATH.
loop_notifications() {
  loop_units=${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user
  if [ ! -e "$loop_units/loop-tui-notifications.service" ]; then
    "$HOME/.local/bin/loop" --install-notification-service "$HOME/.local/bin/loopd" || return
  fi
  loop_path=$loop_units/loop-tui-notifications.service.d/path.conf
  loop_want='[Service]
Environment=PATH=%h/.local/bin:/usr/local/bin:/usr/bin:/bin'
  if [ "$(cat "$loop_path" 2>/dev/null)" != "$loop_want" ]; then
    mkdir -p "${loop_path%/*}" && printf '%s\n' "$loop_want" > "$loop_path" || return
    # A system without the user's systemd running takes it up at the next login.
    if systemctl --user daemon-reload 2>/dev/null; then
      systemctl --user try-restart loop-tui-notifications.service 2>/dev/null || true
    fi
  fi
}
