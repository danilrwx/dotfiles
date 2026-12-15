"""Generate the Pomera Labwc configuration and transparent pointer theme."""
from pathlib import Path
import struct
import xml.etree.ElementTree as ET

# Labwc 0.8.3 rejects diagonal SnapToEdge directions.
config = ET.parse(Path(__file__).resolve().parents[1] / "labwc/rc.xml")
keyboard = config.find("keyboard")
for binding in keyboard.findall("keybind"):
    if binding.get("key") in ("W-S-h", "W-S-j", "W-S-k", "W-S-l"):
        keyboard.remove(binding)
output = Path.home() / ".local/share/dotfiles/pomera/rc.xml"
output.parent.mkdir(parents=True, exist_ok=True)
ET.indent(config)
config.write(output, encoding="utf-8", xml_declaration=True)

cursors = Path.home() / ".icons/Pomera/cursors"
cursors.mkdir(parents=True, exist_ok=True)
image = 0xfffd0002
header = struct.pack("<16I", 0x72756358, 16, 65536, 1, image, 24, 28,
                     36, image, 24, 1, 24, 24, 0, 0, 0)
(cursors / "blank").write_bytes(header + bytes(24 * 24 * 4))
for shape in Path("/usr/share/icons/Adwaita/cursors").glob("*"):
    target = cursors / shape.name
    if not target.is_symlink() and not target.exists():
        target.symlink_to("blank")
