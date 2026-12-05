// osascript -l JavaScript terminal-profile.js NAME PALETTE FONT SIZE LINE_SPACING
// A Foot [colors] section as the Terminal.app profile NAME, written into its preferences.
// Terminal keeps colors and the font as archived AppKit objects, so AppKit makes them.
ObjC.import('AppKit');

const ANSI = ['Black', 'Red', 'Green', 'Yellow', 'Blue', 'Magenta', 'Cyan', 'White'];

function palette(path) {
  const text = ObjC.unwrap($.NSString.stringWithContentsOfFileEncodingError(path, $.NSUTF8StringEncoding, null));
  if (typeof text !== 'string') throw new Error('Cannot read ' + path);
  const colors = {};
  let inside = false;
  for (const line of text.split('\n')) {
    if (line.startsWith('[')) {
      inside = line.trim() === '[colors]';
      continue;
    }
    const pair = inside && line.match(/^([a-z0-9-]+)\s*=\s*(.*\S)\s*$/);
    if (pair) colors[pair[1]] = pair[2];
  }
  return colors;
}

function archived(object) {
  return $.NSKeyedArchiver.archivedDataWithRootObjectRequiringSecureCodingError(object, false, null);
}

function color(hex) {
  if (!/^[0-9a-fA-F]{6}$/.test(hex || '')) throw new Error('Not a color: ' + hex);
  const part = at => parseInt(hex.substr(at, 2), 16) / 255;
  return archived($.NSColor.colorWithSRGBRedGreenBlueAlpha(part(0), part(2), part(4), 1));
}

function run(argv) {
  const [name, path, fontName, fontSize, lineSpacing] = argv;
  const colors = palette(path);
  const size = Number(fontSize);

  let font = $.NSFont.fontWithNameSize(fontName, size);
  if (font.isNil()) {
    console.log(fontName + ' is not installed: ' + name + ' uses the system monospace font.');
    font = $.NSFont.userFixedPitchFontOfSize(size);
  }

  const profile = $.NSMutableDictionary.alloc.init;
  const set = (key, value) => profile.setObjectForKey(value, $(key));
  const flag = value => $.NSNumber.numberWithBool(value);

  set('name', $(name));
  set('type', $('Window Settings'));
  set('ProfileCurrentVersion', $.NSNumber.numberWithDouble(2.07));
  set('Font', archived(font));
  set('FontAntialias', flag(true));
  set('FontHeightSpacing', $.NSNumber.numberWithDouble(Number(lineSpacing)));

  set('BackgroundColor', color(colors.background));
  set('TextColor', color(colors.foreground));
  set('TextBoldColor', color(colors.foreground));
  // Foot's cursor is "text-under-it the-cursor"; Terminal has the cursor's color only.
  set('CursorColor', color((colors.cursor || '').split(/\s+/)[1]));
  set('SelectionColor', color(colors['selection-background']));
  ANSI.forEach((ansi, index) => {
    set('ANSI' + ansi + 'Color', color(colors['regular' + index]));
    set('ANSIBright' + ansi + 'Color', color(colors['bright' + index]));
  });

  // As in Kitty: Option is Alt, bold stays the same color, no bell, 10000 lines back.
  set('useOptionAsMetaKey', flag(true));
  set('UseBrightBold', flag(false));
  set('Bell', flag(false));
  set('VisualBell', flag(false));
  set('CursorBlink', flag(false));
  set('ShouldLimitScrollback', $.NSNumber.numberWithInt(1));
  set('ScrollbackLines', $.NSNumber.numberWithInt(10000));
  // Close the window when the shell exits cleanly.
  set('shellExitAction', $.NSNumber.numberWithInt(1));

  // The other profiles stay as they are.
  const preferences = $.NSUserDefaults.alloc.initWithSuiteName('com.apple.Terminal');
  const existing = preferences.dictionaryForKey('Window Settings');
  const profiles = existing.isNil()
    ? $.NSMutableDictionary.alloc.init
    : $.NSMutableDictionary.dictionaryWithDictionary(existing);
  profiles.setObjectForKey(profile, $(name));
  preferences.setObjectForKey(profiles, $('Window Settings'));
  preferences.synchronize;
}
