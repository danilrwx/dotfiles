# macOS host integration using the system tools.
# shellcheck shell=sh

# The SSH agent as a LaunchAgent on a fixed socket path, the same path as on Debian: every
# shell, tmux and the development VM find it without asking launchd.
macos_agent() {
  mac_label=com.openssh.ssh-agent-fixed
  mac_domain=gui/$(id -u)
  mac_agents=$HOME/Library/LaunchAgents
  mac_plist=$mac_agents/$mac_label.plist
  mac_socket=$HOME/.local/state/dotfiles/ssh-agent/agent.sock
  mkdir -p "$mac_agents" && mkdir -p -m 700 "${mac_socket%/*}" || return

  # The LaunchAgent from its template, with this user's paths.
  mac_tmp=$(mktemp "$mac_agents/.ssh-agent.XXXXXXXX") || return
  if ! cp lib/ssh-agent-macos.plist.in "$mac_tmp" ||
    ! plutil -replace EnvironmentVariables.SSH_ASKPASS -string "$HOME/dotfiles/bin/x-askpass" "$mac_tmp" ||
    ! plutil -replace Sockets.Listeners.SockPathName -string "$mac_socket" "$mac_tmp" ||
    ! plutil -lint "$mac_tmp"; then
    rm -f "$mac_tmp"
    return 1
  fi

  # Restart the agent only for a changed LaunchAgent or a dead socket: a restart drops
  # the loaded keys.
  if same_file "$mac_tmp" "$mac_plist"; then
    rm -f "$mac_tmp"
    if ssh_agent_alive "$mac_socket"; then return 0; fi
  else
    replace_file "$mac_tmp" "$mac_plist" || return
  fi

  launchctl bootout "$mac_domain/$mac_label" 2>/dev/null || true
  # launchd binds the path itself; a stale socket or link there would stop it.
  if [ -S "$mac_socket" ] || [ -L "$mac_socket" ]; then rm -f "$mac_socket" || return; fi
  launchctl bootstrap "$mac_domain" "$mac_plist" || return
  log 'The SSH agent restarted. Load the key again: open a new terminal.'

  # launchd starts the agent on the first connection; give it a few seconds.
  for mac_attempt in 1 2 3 4 5 6; do
    if ssh_agent_alive "$mac_socket"; then return 0; fi
    [ "$mac_attempt" = 6 ] || sleep 1
  done
  log 'The macOS SSH agent is unavailable.'
  return 1
}

# Images copied on the Mac, Cmd+Shift+4 screenshots included, also go to
# ~/vm-exchange/screenshots for the development VM: launchd keeps bin/clip-watch running.
macos_clip_watch() {
  watch_label=com.dotfiles.clip-watch
  watch_agents=$HOME/Library/LaunchAgents
  watch_plist=$watch_agents/$watch_label.plist
  mkdir -p "$watch_agents" || return

  watch_tmp=$(mktemp "$watch_agents/.clip-watch.XXXXXXXX") || return
  if ! cp lib/clip-watch-macos.plist.in "$watch_tmp" ||
    ! plutil -replace ProgramArguments.3 -string "$HOME/dotfiles/bin/clip-watch" "$watch_tmp" ||
    ! plutil -lint "$watch_tmp" >/dev/null; then
    rm -f "$watch_tmp"
    return 1
  fi

  # Nothing to do when the LaunchAgent is unchanged and loaded.
  if same_file "$watch_tmp" "$watch_plist"; then
    rm -f "$watch_tmp"
    if launchctl print "gui/$(id -u)/$watch_label" >/dev/null 2>&1; then return 0; fi
  else
    replace_file "$watch_tmp" "$watch_plist" || return
  fi
  launchctl bootout "gui/$(id -u)/$watch_label" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$watch_plist"
}

# ./install --remove-agent: stop the managed SSH agent and archive its LaunchAgent.
macos_remove_agent() {
  mac_label=com.openssh.ssh-agent-fixed
  mac_plist=$HOME/Library/LaunchAgents/$mac_label.plist
  launchctl bootout "gui/$(id -u)/$mac_label" 2>/dev/null || true
  backup_existing "$mac_plist"
}

# User preferences through defaults(1); only crash reporting and Spotlight indexing
# need sudo.
macos_defaults() {
  # Screenshots go to the clipboard; macos_clip_watch saves them for the development VM.
  defaults write com.apple.screencapture target-screenshot -string clipboard &&
  defaults write com.apple.screencapture show-thumbnail -bool false &&
  defaults write com.apple.screencapture disable-shadow -bool true &&
  defaults write com.apple.screencapture include-date -bool false &&

  # Animations off or short; the Dock hidden, without recent apps or reordered Spaces.
  defaults write NSGlobalDomain NSAutomaticWindowAnimationsEnabled -bool false &&
  defaults write NSGlobalDomain NSWindowResizeTime -float 0.001 &&
  defaults write com.apple.dock launchanim -bool false &&
  defaults write com.apple.dock expose-animation-duration -float 0.1 &&
  defaults write com.apple.dock autohide -bool true &&
  defaults write com.apple.dock autohide-delay -float 0 &&
  defaults write com.apple.dock autohide-time-modifier -float 0 &&
  defaults write com.apple.dock show-recents -bool false &&
  defaults write com.apple.dock mru-spaces -bool false &&
  defaults write com.apple.dock mineffect -string scale &&

  # Finder: extensions and the path bar shown, search in the current folder, no desktop
  # icons, no .DS_Store on network and USB volumes.
  defaults write com.apple.finder DisableAllAnimations -bool true &&
  defaults write com.apple.finder QuitMenuItem -bool true &&
  defaults write NSGlobalDomain AppleShowAllExtensions -bool true &&
  defaults write com.apple.finder FXEnableExtensionChangeWarning -bool false &&
  defaults write com.apple.finder ShowPathbar -bool true &&
  defaults write com.apple.finder FXDefaultSearchScope -string SCcf &&
  defaults write com.apple.finder CreateDesktop -bool false &&
  defaults write com.apple.desktopservices DSDontWriteNetworkStores -bool true &&
  defaults write com.apple.desktopservices DSDontWriteUSBStores -bool true &&

  # Keyboard: fast key repeat instead of the accent menu, no automatic corrections.
  defaults write NSGlobalDomain ApplePressAndHoldEnabled -bool false &&
  defaults write NSGlobalDomain KeyRepeat -int 2 &&
  defaults write NSGlobalDomain InitialKeyRepeat -int 15 &&
  defaults write NSGlobalDomain NSAutomaticSpellingCorrectionEnabled -bool false &&
  defaults write NSGlobalDomain WebAutomaticSpellingCorrectionEnabled -bool false &&
  defaults write NSGlobalDomain NSAutomaticQuoteSubstitutionEnabled -bool false &&
  defaults write NSGlobalDomain NSAutomaticDashSubstitutionEnabled -bool false &&

  # Siri and dictation off.
  defaults write com.apple.assistant.support 'Assistant Enabled' -bool false &&
  defaults write com.apple.assistant.support 'Dictation Enabled' -bool false &&
  defaults write com.apple.Siri VoiceTriggerUserEnabled -bool false &&
  defaults write com.apple.Siri StatusMenuVisible -bool false &&
  defaults write com.apple.HIToolbox AppleDictationAutoEnable -int 0 &&
  defaults write com.apple.speech.recognition.AppleSpeechRecognition.prefs DictationIMMasterDictationEnabled -bool false &&

  # AirDrop, Handoff, personalized ads and Spotlight suggestions off.
  defaults write com.apple.NetworkBrowser DisableAirDrop -bool true &&
  defaults -currentHost write com.apple.coreservices.useractivityd ActivityAdvertisingAllowed -bool false &&
  defaults -currentHost write com.apple.coreservices.useractivityd ActivityReceivingAllowed -bool false &&
  defaults write com.apple.AdLib allowApplePersonalizedAdvertising -bool false &&
  defaults write com.apple.AdLib allowIdentifierForAdvertising -bool false &&
  defaults write com.apple.AdLib forceLimitAdTracking -bool true &&
  defaults write com.apple.lookup.shared LookupSuggestionsDisabled -bool true &&

  # Documents save locally, in an expanded save panel.
  defaults write NSGlobalDomain NSDocumentSaveNewDocumentsToCloud -bool false &&
  defaults write NSGlobalDomain NSNavPanelExpandedStateForSaveMode -bool true &&
  defaults write com.apple.TimeMachine DoNotOfferNewDisksForBackup -bool true &&
  defaults write NSGlobalDomain NSSplitViewItemSidebarDefaultsToFloatingAppearance -bool false || return

  if sw_vers -productVersion | awk -F. '$1 > 26 || ($1 == 26 && $2 >= 4) { found = 1 } END { exit !found }'; then
    defaults write NSGlobalDomain NSConvolutionOverride1 -float 1 || return
  fi

  # System-wide: no crash reports to Apple or developers; Spotlight indexing on.
  mac_diagnostics='/Library/Application Support/CrashReporter/DiagnosticMessagesHistory.plist'
  sudo /usr/bin/defaults write "$mac_diagnostics" AutoSubmit -bool false &&
  sudo /usr/bin/defaults write "$mac_diagnostics" ThirdPartyDataSubmit -bool false &&
  sudo /usr/bin/mdutil -a -i on || return

  killall Dock Finder SystemUIServer screencaptureui 2>/dev/null || true
  log 'Sign out and back in to apply the remaining macOS defaults.'
  log 'By hand, in System Settings (see README): Spotlight results and privacy, Caps Lock as Control.'
}

# Everything ./install does on macOS before the shared configs.
macos_host() {
  ssh_confirm_config &&
    macos_agent &&
    macos_defaults &&
    macos_clip_watch &&
    install_iosevka "$HOME/Library/Fonts"
}
