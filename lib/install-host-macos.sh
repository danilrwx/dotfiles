# macOS host integration using the system tools.
# shellcheck shell=sh

macos_agent() {
  mac_label=com.openssh.ssh-agent-fixed
  mac_domain=gui/$(id -u)
  mac_agents=$HOME/Library/LaunchAgents
  mac_plist=$mac_agents/$mac_label.plist
  mkdir -p "$mac_agents" || return
  mac_tmp=$(mktemp "$mac_agents/.ssh-agent.XXXXXXXX") || return
  if ! cp lib/ssh-agent-macos.plist.in "$mac_tmp" ||
    ! plutil -replace EnvironmentVariables.SSH_ASKPASS -string "$HOME/dotfiles/bin/x-askpass" "$mac_tmp"; then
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

macos_defaults() {
  defaults write com.apple.screencapture target-screenshot -string clipboard &&
  defaults write com.apple.screencapture show-thumbnail -bool false &&
  defaults write com.apple.screencapture disable-shadow -bool true &&
  defaults write com.apple.screencapture include-date -bool false &&

  defaults write NSGlobalDomain NSAutomaticWindowAnimationsEnabled -bool false &&
  defaults write NSGlobalDomain NSWindowResizeTime -float 0.001 &&
  defaults write com.apple.dock launchanim -bool false &&
  defaults write com.apple.dock expose-animation-duration -float 0.1 &&
  defaults write com.apple.dock autohide-delay -float 0 &&
  defaults write com.apple.dock autohide-time-modifier -float 0 &&
  defaults write com.apple.dock show-recents -bool false &&
  defaults write com.apple.dock mru-spaces -bool false &&
  defaults write com.apple.dock mineffect -string scale &&

  defaults write com.apple.finder DisableAllAnimations -bool true &&
  defaults write com.apple.finder QuitMenuItem -bool true &&
  defaults write NSGlobalDomain AppleShowAllExtensions -bool true &&
  defaults write com.apple.finder FXEnableExtensionChangeWarning -bool false &&
  defaults write com.apple.finder ShowPathbar -bool true &&
  defaults write com.apple.finder FXDefaultSearchScope -string SCcf &&
  defaults write com.apple.finder CreateDesktop -bool false &&
  defaults write com.apple.desktopservices DSDontWriteNetworkStores -bool true &&
  defaults write com.apple.desktopservices DSDontWriteUSBStores -bool true &&

  defaults write NSGlobalDomain ApplePressAndHoldEnabled -bool false &&
  defaults write NSGlobalDomain KeyRepeat -int 2 &&
  defaults write NSGlobalDomain InitialKeyRepeat -int 15 &&
  defaults write NSGlobalDomain NSAutomaticSpellingCorrectionEnabled -bool false &&
  defaults write NSGlobalDomain WebAutomaticSpellingCorrectionEnabled -bool false &&
  defaults write NSGlobalDomain NSAutomaticQuoteSubstitutionEnabled -bool false &&
  defaults write NSGlobalDomain NSAutomaticDashSubstitutionEnabled -bool false &&

  defaults write com.apple.assistant.support 'Assistant Enabled' -bool false &&
  defaults write com.apple.assistant.support 'Dictation Enabled' -bool false &&
  defaults write com.apple.Siri VoiceTriggerUserEnabled -bool false &&
  defaults write com.apple.Siri StatusMenuVisible -bool false &&
  defaults write com.apple.HIToolbox AppleDictationAutoEnable -int 0 &&
  defaults write com.apple.speech.recognition.AppleSpeechRecognition.prefs DictationIMMasterDictationEnabled -bool false &&

  defaults write com.apple.NetworkBrowser DisableAirDrop -bool true &&
  defaults -currentHost write com.apple.coreservices.useractivityd ActivityAdvertisingAllowed -bool false &&
  defaults -currentHost write com.apple.coreservices.useractivityd ActivityReceivingAllowed -bool false &&
  defaults write com.apple.AdLib allowApplePersonalizedAdvertising -bool false &&
  defaults write com.apple.AdLib allowIdentifierForAdvertising -bool false &&
  defaults write com.apple.AdLib forceLimitAdTracking -bool true &&
  defaults write com.apple.lookup.shared LookupSuggestionsDisabled -bool true &&

  defaults write NSGlobalDomain NSDocumentSaveNewDocumentsToCloud -bool false &&
  defaults write NSGlobalDomain NSNavPanelExpandedStateForSaveMode -bool true &&
  defaults write com.apple.TimeMachine DoNotOfferNewDisksForBackup -bool true &&
  defaults write NSGlobalDomain NSSplitViewItemSidebarDefaultsToFloatingAppearance -bool false || return

  if sw_vers -productVersion | awk -F. '$1 > 26 || ($1 == 26 && $2 >= 4) { found = 1 } END { exit !found }'; then
    defaults write NSGlobalDomain NSConvolutionOverride1 -float 1 || return
  fi

  mac_diagnostics='/Library/Application Support/CrashReporter/DiagnosticMessagesHistory.plist'
  sudo /usr/bin/defaults write "$mac_diagnostics" AutoSubmit -bool false &&
  sudo /usr/bin/defaults write "$mac_diagnostics" ThirdPartyDataSubmit -bool false &&
  sudo /usr/bin/mdutil -a -i off || return

  killall Dock Finder SystemUIServer screencaptureui 2>/dev/null || true
  log 'Sign out and back in to apply the remaining macOS defaults.'
}

macos_host() {
  ssh_confirm_config &&
    macos_agent &&
    macos_defaults &&
    install_iosevka "$HOME/Library/Fonts"
}
