"""Make an importable macOS Terminal profile from the canonical Foot palette."""

import configparser
from pathlib import Path
import plistlib
import sys


def archive(objects, class_name):
    class_id = len(objects) + 1
    objects[0]["$class"] = plistlib.UID(class_id)
    return plistlib.dumps({
        "$archiver": "NSKeyedArchiver",
        "$version": 100000,
        "$top": {"root": plistlib.UID(1)},
        "$objects": ["$null", *objects, {
            "$classname": class_name,
            "$classes": [class_name, "NSObject"],
        }],
    }, fmt=plistlib.FMT_BINARY)


def color(hex_rgb):
    if len(hex_rgb) != 6:
        raise ValueError(f"Expected a six-digit RGB color, got {hex_rgb!r}")
    rgb = (int(hex_rgb[i:i + 2], 16) / 255 for i in (0, 2, 4))
    encoded = (" ".join(f"{channel:.9f}" for channel in rgb) + "\x00").encode()
    return archive([{"NSColorSpace": 1, "NSRGB": encoded}], "NSColor")


def make_profile(source):
    ini = configparser.ConfigParser()
    with source.open(encoding="utf-8") as f:
        ini.read_file(f)
    palette = ini["colors"]
    profile = {
        "name": "Pastel",
        "type": "Window Settings",
        "ProfileCurrentVersion": 2.07,
        "BackgroundColor": color(palette["background"]),
        "TextColor": color(palette["foreground"]),
        "TextBoldColor": color(palette["foreground"]),
        "CursorColor": color(palette["cursor"].split()[-1]),
        "SelectionColor": color(palette["selection-background"]),
        "Font": archive([{"NSName": plistlib.UID(2), "NSSize": 14.0, "NSfFlags": 16}, "Iosevka-Regular"], "NSFont"),
    }
    names = ("Black", "Red", "Green", "Yellow", "Blue", "Magenta", "Cyan", "White")
    for index, name in enumerate(names):
        profile[f"ANSI{name}Color"] = color(palette[f"regular{index}"])
        profile[f"ANSIBright{name}Color"] = color(palette[f"bright{index}"])
    return profile


if __name__ == "__main__":
    with Path(sys.argv[2]).open("wb") as output:
        plistlib.dump(make_profile(Path(sys.argv[1])), output)
