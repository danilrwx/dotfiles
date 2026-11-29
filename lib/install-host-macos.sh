# macOS host integration using the system tools and Command Line Tools Python.
# shellcheck shell=sh

macos_agent() {
  mac_label=com.openssh.ssh-agent-fixed
  mac_domain=gui/$(id -u)
  mac_agents=$HOME/Library/LaunchAgents
  mac_plist=$mac_agents/$mac_label.plist
  mkdir -p "$mac_agents" || return
  mac_tmp=$(mktemp "$mac_agents/.ssh-agent.XXXXXXXX") || return
  if ! python3 - "$mac_tmp" <<'PY'
import os
import plistlib
import sys

with open("lib/ssh-agent-macos.plist.in", "rb") as f:
    plist = plistlib.load(f)
environment = plist["EnvironmentVariables"]
environment["SSH_ASKPASS"] = environment["SSH_ASKPASS"].replace("$HOME", os.environ["HOME"])
with open(sys.argv[1], "wb") as f:
    plistlib.dump(plist, f)
PY
  then
    rm -f "$mac_tmp"
    return 1
  fi
  if ! plutil -lint "$mac_tmp"; then rm -f "$mac_tmp"; return 1; fi

  mac_restart=0
  if [ ! -L "$mac_plist" ] && cmp -s "$mac_tmp" "$mac_plist"; then
    rm -f "$mac_tmp"
  else
    if [ -e "$mac_plist" ] || [ -L "$mac_plist" ]; then
      backup "$mac_plist" || { rm -f "$mac_tmp"; return 1; }
    fi
    mv "$mac_tmp" "$mac_plist" || { rm -f "$mac_tmp"; return 1; }
    mac_restart=1
  fi

  mac_socket=$(launchctl getenv SSH_AUTH_SOCK_FIXED) || mac_socket=
  if [ "$mac_restart" = 1 ] || [ -z "$mac_socket" ] || ! ssh_agent_alive "$mac_socket"; then
    launchctl bootout "$mac_domain/$mac_label" 2>/dev/null || true
    launchctl bootstrap "$mac_domain" "$mac_plist" || return
    log 'The SSH agent restarted. Open a new terminal or source ~/.zshrc for the new socket.'
    mac_socket=$(launchctl getenv SSH_AUTH_SOCK_FIXED) || return
  fi
  if [ -z "$mac_socket" ] || ! ssh_agent_alive "$mac_socket"; then
    log 'The macOS SSH agent is unavailable.'
    return 1
  fi
}

macos_remove_agent() {
  mac_label=com.openssh.ssh-agent-fixed
  mac_plist=$HOME/Library/LaunchAgents/$mac_label.plist
  launchctl bootout "gui/$(id -u)/$mac_label" 2>/dev/null || true
  if [ -e "$mac_plist" ] || [ -L "$mac_plist" ]; then backup "$mac_plist" || return; fi
}

macos_touch_id() {
  mac_pam=/etc/pam.d/sudo_local
  mac_pam_input=$mac_pam.template
  if [ -f "$mac_pam" ]; then
    mac_pam_input=$mac_pam
    if grep -Eq '^[[:space:]]*auth[[:space:]]+sufficient[[:space:]]+pam_tid\.so([[:space:]]|$)' "$mac_pam"; then
      return 0
    fi
  fi
  mac_pam_tmp=$(mktemp) || return
  mac_pam_result=0
  awk '
    /^[[:space:]]*#[[:space:]]*auth[[:space:]]+sufficient[[:space:]]+pam_tid\.so([[:space:]]|$)/ && !enabled {
      sub(/^[[:space:]]*#[[:space:]]*/, "")
      enabled = 1
    }
    { lines[NR] = $0 }
    END {
      if (!enabled) print "auth sufficient pam_tid.so"
      for (i = 1; i <= NR; i++) print lines[i]
    }
  ' "$mac_pam_input" > "$mac_pam_tmp" && put "$mac_pam" 644 "$mac_pam_tmp" || mac_pam_result=$?
  rm -f "$mac_pam_tmp"
  return "$mac_pam_result"
}

macos_defaults() {
  defaults write com.apple.assistant.support 'Assistant Enabled' -bool false &&
  defaults write com.apple.Siri StatusMenuVisible -bool false &&
  defaults write com.apple.HIToolbox AppleDictationAutoEnable -bool false &&
  defaults write com.apple.speech.recognition.AppleSpeechRecognition.prefs DictationIMMasterDictationEnabled -bool false &&
  defaults write NSGlobalDomain WebAutomaticSpellingCorrectionEnabled -bool false &&
  defaults write NSGlobalDomain NSDocumentSaveNewDocumentsToCloud -bool false &&
  defaults write com.apple.dock show-recents -bool false &&
  defaults write com.apple.NetworkBrowser DisableAirDrop -bool true &&
  defaults -currentHost write com.apple.coreservices.useractivityd ActivityAdvertisingAllowed -bool false &&
  defaults -currentHost write com.apple.coreservices.useractivityd ActivityReceivingAllowed -bool false &&
  defaults write com.apple.AdLib allowApplePersonalizedAdvertising -bool false &&
  defaults write com.apple.screencapture include-date -bool false &&
  defaults write NSGlobalDomain NSSplitViewItemSidebarDefaultsToFloatingAppearance -bool false || return

  if sw_vers -productVersion | awk -F. '$1 > 26 || ($1 == 26 && $2 >= 4) { found = 1 } END { exit !found }'; then
    defaults write NSGlobalDomain NSConvolutionOverride1 -float 0 || return
  fi

  mac_diagnostics='/Library/Application Support/CrashReporter/DiagnosticMessagesHistory.plist'
  sudo /usr/bin/defaults write "$mac_diagnostics" AutoSubmit -bool false &&
  sudo /usr/bin/defaults write "$mac_diagnostics" ThirdPartyDataSubmit -bool false &&
  sudo /usr/bin/mdutil -a -i off || return

  killall Dock SystemUIServer 2>/dev/null || true
  log 'Sign out and back in to apply the remaining macOS defaults.'
}

macos_terminal() {
  mac_terminal_dir=$HOME/Library/Application\ Support/dotfiles
  mac_terminal=$mac_terminal_dir/Pastel.terminal
  mkdir -p "$mac_terminal_dir" || return
  mac_terminal_tmp=$(mktemp "$mac_terminal_dir/.pastel.XXXXXXXX") || return
  if ! python3 lib/terminal-profile.py config/foot/pastel.ini "$mac_terminal_tmp"; then
    rm -f "$mac_terminal_tmp"
    return 1
  fi
  if [ ! -L "$mac_terminal" ] && cmp -s "$mac_terminal_tmp" "$mac_terminal"; then
    rm -f "$mac_terminal_tmp"
    return 0
  fi
  if [ -e "$mac_terminal" ] || [ -L "$mac_terminal" ]; then
    backup "$mac_terminal" || { rm -f "$mac_terminal_tmp"; return 1; }
  fi
  mv "$mac_terminal_tmp" "$mac_terminal" || { rm -f "$mac_terminal_tmp"; return 1; }
  log "Terminal profile: $mac_terminal"
}

macos_host() {
  ssh_confirm_config &&
    macos_agent &&
    macos_touch_id &&
    macos_defaults &&
    install_iosevka "$HOME/Library/Fonts" &&
    macos_terminal
}
