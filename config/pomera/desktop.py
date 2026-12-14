"""Create the transparent pointer theme for the Pomera."""
from pathlib import Path
import struct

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
