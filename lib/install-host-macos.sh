# macOS: the SSH agent, preferences.
# shellcheck shell=sh

# The SSH agent on a fixed socket, the same path as on Debian, so shells, tmux and the
# VM always find it.
macos_agent() {
  mac_label=com.openssh.ssh-agent-fixed
  mac_domain=gui/$(id -u)
  mac_agents=$HOME/Library/LaunchAgents
  mac_plist=$mac_agents/$mac_label.plist
  mac_socket=$HOME/.local/state/dotfiles/ssh-agent/agent.sock
  # shellcheck disable=SC2174 # only the last directory is private
  mkdir -p "$mac_agents" && mkdir -p -m 700 "${mac_socket%/*}" || return

  # Fill the template with this user's paths.
  mac_tmp=$(mktemp "$mac_agents/.ssh-agent.XXXXXXXX") || return
  if ! cp lib/ssh-agent-macos.plist.in "$mac_tmp" ||
    ! plutil -replace EnvironmentVariables.SSH_ASKPASS -string "$HOME/dotfiles/bin/x-askpass" "$mac_tmp" ||
    ! plutil -replace Sockets.Listeners.SockPathName -string "$mac_socket" "$mac_tmp" ||
    ! plutil -lint "$mac_tmp"; then
    rm -f "$mac_tmp"
    return 1
  fi

  # A restart drops the loaded keys: only when the plist changed or the agent is dead.
  if same_file "$mac_tmp" "$mac_plist"; then
    rm -f "$mac_tmp"
    if ssh_agent_alive "$mac_socket"; then return 0; fi
  else
    replace_file "$mac_tmp" "$mac_plist" || return
  fi

  launchctl bootout "$mac_domain/$mac_label" 2>/dev/null || true
  # launchd binds the path itself; a stale socket would block it.
  if [ -S "$mac_socket" ] || [ -L "$mac_socket" ]; then rm -f "$mac_socket" || return; fi
  launchctl bootstrap "$mac_domain" "$mac_plist" || return
  log 'The SSH agent restarted. Load the key again: open a new terminal.'

  # Give it a few seconds to answer.
  for mac_attempt in 1 2 3 4 5 6; do
    if ssh_agent_alive "$mac_socket"; then return 0; fi
    [ "$mac_attempt" = 6 ] || sleep 1
  done
  log 'The macOS SSH agent is unavailable.'
  return 1
}

# The development VM belongs to the system, not to a terminal window: launchd starts
# it at login and keeps its process, which with the vz driver is the VM itself. Started
# from a window it is the window's, and Terminal takes it along when the window is
# closed. vm/vm start and stop ask launchd; box only connects.
#
# The VM forwards the agent of whoever starts it, so it is given the fixed socket.
#
# Only keys of dictionaries are filled in here. plutil does not replace an element
# of a list by its number, it puts a new one before it; so the program is a line of
# shell, which finds the home by itself.
macos_vm_agent() {
  mac_label=dotfiles.vm
  mac_domain=gui/$(id -u)
  mac_agents=$HOME/Library/LaunchAgents
  mac_plist=$mac_agents/$mac_label.plist
  mkdir -p "$mac_agents" "$HOME/Library/Logs" || return

  mac_tmp=$(mktemp "$mac_agents/.vm.XXXXXXXX") || return
  if ! cp lib/vm-macos.plist.in "$mac_tmp" ||
    ! plutil -replace EnvironmentVariables.PATH -string "$HOME/.local/opt/lima/bin:/usr/bin:/bin:/usr/sbin:/sbin" "$mac_tmp" ||
    ! plutil -replace EnvironmentVariables.SSH_AUTH_SOCK -string "$HOME/.local/state/dotfiles/ssh-agent/agent.sock" "$mac_tmp" ||
    ! plutil -replace StandardOutPath -string "$HOME/Library/Logs/dotfiles-vm.log" "$mac_tmp" ||
    ! plutil -replace StandardErrorPath -string "$HOME/Library/Logs/dotfiles-vm.log" "$mac_tmp" ||
    ! plutil -lint "$mac_tmp"; then
    rm -f "$mac_tmp"
    return 1
  fi

  # Loading it starts a VM that is stopped; one that runs is left as it is, and so
  # is the agent while its file has not changed.
  if same_file "$mac_tmp" "$mac_plist"; then
    rm -f "$mac_tmp"
    if launchctl print "$mac_domain/$mac_label" >/dev/null 2>&1; then return 0; fi
  else
    replace_file "$mac_tmp" "$mac_plist" || return
    launchctl bootout "$mac_domain/$mac_label" 2>/dev/null || true
  fi
  launchctl bootstrap "$mac_domain" "$mac_plist"
}

# ./install --remove-agent
macos_remove_agent() {
  mac_label=com.openssh.ssh-agent-fixed
  mac_plist=$HOME/Library/LaunchAgents/$mac_label.plist
  launchctl bootout "gui/$(id -u)/$mac_label" 2>/dev/null || true
  backup_existing "$mac_plist"
}

# Preferences. Only crash reporting and Spotlight need sudo.
macos_defaults() {
  # Screenshots go to the clipboard; box pastes them into the machine we work on.
  defaults write com.apple.screencapture target-screenshot -string clipboard &&
  defaults write com.apple.screencapture show-thumbnail -bool false &&
  defaults write com.apple.screencapture disable-shadow -bool true &&
  defaults write com.apple.screencapture include-date -bool false &&

  # Animations off; the Dock hidden and plain.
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

  # A double click on a title bar fills the screen, with no margins around the window.
  defaults write NSGlobalDomain AppleActionOnDoubleClick -string Fill &&
  defaults write com.apple.WindowManager EnableTiledWindowMargins -bool false &&

  # Finder: extensions, the path bar, search here, no desktop icons, no .DS_Store on
  # network and USB drives.
  defaults write com.apple.finder DisableAllAnimations -bool true &&
  defaults write com.apple.finder QuitMenuItem -bool true &&
  defaults write NSGlobalDomain AppleShowAllExtensions -bool true &&
  defaults write com.apple.finder FXEnableExtensionChangeWarning -bool false &&
  defaults write com.apple.finder ShowPathbar -bool true &&
  defaults write com.apple.finder FXDefaultSearchScope -string SCcf &&
  defaults write com.apple.finder CreateDesktop -bool false &&
  defaults write com.apple.desktopservices DSDontWriteNetworkStores -bool true &&
  defaults write com.apple.desktopservices DSDontWriteUSBStores -bool true &&

  # Keyboard: fast repeat, no autocorrect.
  defaults write NSGlobalDomain ApplePressAndHoldEnabled -bool false &&
  defaults write NSGlobalDomain KeyRepeat -int 2 &&
  defaults write NSGlobalDomain InitialKeyRepeat -int 15 &&
  defaults write NSGlobalDomain NSAutomaticSpellingCorrectionEnabled -bool false &&
  defaults write NSGlobalDomain WebAutomaticSpellingCorrectionEnabled -bool false &&
  defaults write NSGlobalDomain NSAutomaticQuoteSubstitutionEnabled -bool false &&
  defaults write NSGlobalDomain NSAutomaticDashSubstitutionEnabled -bool false &&

  # No Siri, no dictation.
  defaults write com.apple.assistant.support 'Assistant Enabled' -bool false &&
  defaults write com.apple.assistant.support 'Dictation Enabled' -bool false &&
  defaults write com.apple.Siri VoiceTriggerUserEnabled -bool false &&
  defaults write com.apple.Siri StatusMenuVisible -bool false &&
  defaults write com.apple.HIToolbox AppleDictationAutoEnable -int 0 &&
  defaults write com.apple.speech.recognition.AppleSpeechRecognition.prefs DictationIMMasterDictationEnabled -bool false &&

  # No AirDrop, Handoff, ad tracking or lookup suggestions.
  defaults write com.apple.NetworkBrowser DisableAirDrop -bool true &&
  defaults -currentHost write com.apple.coreservices.useractivityd ActivityAdvertisingAllowed -bool false &&
  defaults -currentHost write com.apple.coreservices.useractivityd ActivityReceivingAllowed -bool false &&
  defaults write com.apple.AdLib allowApplePersonalizedAdvertising -bool false &&
  defaults write com.apple.AdLib allowIdentifierForAdvertising -bool false &&
  defaults write com.apple.AdLib forceLimitAdTracking -bool true &&
  defaults write com.apple.lookup.shared LookupSuggestionsDisabled -bool true &&

  # Save locally, with the full save panel.
  defaults write NSGlobalDomain NSDocumentSaveNewDocumentsToCloud -bool false &&
  defaults write NSGlobalDomain NSNavPanelExpandedStateForSaveMode -bool true &&
  defaults write com.apple.TimeMachine DoNotOfferNewDisksForBackup -bool true &&
  defaults write NSGlobalDomain NSSplitViewItemSidebarDefaultsToFloatingAppearance -bool false || return

  if sw_vers -productVersion | awk -F. '$1 > 26 || ($1 == 26 && $2 >= 4) { found = 1 } END { exit !found }'; then
    defaults write NSGlobalDomain NSConvolutionOverride1 -float 1 || return
  fi

  # No crash reports sent; Spotlight indexing on.
  mac_diagnostics='/Library/Application Support/CrashReporter/DiagnosticMessagesHistory.plist'
  sudo /usr/bin/defaults write "$mac_diagnostics" AutoSubmit -bool false &&
  sudo /usr/bin/defaults write "$mac_diagnostics" ThirdPartyDataSubmit -bool false &&
  sudo /usr/bin/mdutil -a -i on || return

  killall Dock Finder SystemUIServer screencaptureui 2>/dev/null || true
  log 'Sign out and back in to apply the remaining macOS defaults.'
  log 'By hand, in System Settings (see README): Spotlight results and privacy, Caps Lock as Control.'
}

macos_host() {
  ssh_confirm_config &&
    macos_agent &&
    macos_defaults &&
    install_iosevka "$HOME/Library/Fonts"
}
