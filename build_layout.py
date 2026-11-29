#!/usr/bin/env python3
"""
Builds the Oʻzbekcha Q (Eski Lotin Q) macOS keyboard layout bundle
based on Apple's built-in Turkish Q (Turkish-QWERTY-PC) layout.
"""

import os
import plistlib
import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent
BUNDLE_NAME = "OzbekchaQ.bundle"
LAYOUT_NAME = "Oʻzbekcha Q"
LAYOUT_FILE = "OzbekchaQ.keylayout"
LAYOUT_ID = "-24112"
BUNDLE_ID = "com.eskilotin.keyboardlayout.ozbekchaq"
TIS_INPUT_SOURCE_ID = f"{BUNDLE_ID}.ozbekchaq"

STATE_NAMES = {
    0: "none",
    1: "s1_circumflex",
    2: "s2_tilde",
    3: "s3_diaeresis",
    4: "s4_acute",
    5: "s5_grave",
}


def dump_turkish_qwerty_pc_uchr() -> bytes:
    """Extract raw UCKeyboardLayout (uchr) data for Turkish-QWERTY-PC from macOS."""
    with tempfile.NamedTemporaryFile(suffix=".uchr", delete=False) as tmp:
        tmp_path = tmp.name

    swift_code = f'''
import Carbon
import Foundation

let filter = [kTISPropertyInputSourceType as String: kTISTypeKeyboardLayout as String] as CFDictionary
let list = TISCreateInputSourceList(filter, true).takeRetainedValue() as! [TISInputSource]
for src in list {{
    let idPtr = TISGetInputSourceProperty(src, kTISPropertyInputSourceID)
    let id = idPtr.map {{ Unmanaged<CFString>.fromOpaque($0).takeUnretainedValue() as String }} ?? ""
    if id == "com.apple.keylayout.Turkish-QWERTY-PC" {{
        if let dataPtr = TISGetInputSourceProperty(src, kTISPropertyUnicodeKeyLayoutData) {{
            let data = Unmanaged<CFData>.fromOpaque(dataPtr).takeUnretainedValue() as Data
            try data.write(to: URL(fileURLWithPath: "{tmp_path}"))
            exit(0)
        }}
    }}
}}
fputs("Turkish-QWERTY-PC not found\\n", stderr)
exit(1)
'''
    try:
        subprocess.run(["swift", "-e", swift_code], check=True)
        return Path(tmp_path).read_bytes()
    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


def xml_escape_output(text: str) -> str:
    """Escape a string for use inside an XML 1.1 attribute value."""
    out = []
    for ch in text:
        cp = ord(ch)
        if cp == 0:
            # U+0000 is invalid even in XML 1.1
            continue
        elif ch == "&":
            out.append("&#x0026;")
        elif ch == "<":
            out.append("&#x003C;")
        elif ch == ">":
            out.append("&#x003E;")
        elif ch == '"':
            out.append("&#x0022;")
        elif ch == "'":
            out.append("&#x0027;")
        elif cp < 0x20 or cp == 0x7F or cp == 0x00A0 or (0xE000 <= cp <= 0xF8FF):
            out.append(f"&#x{cp:04X};")
        else:
            out.append(ch)
    return "".join(out)


def parse_uchr(data: bytes):
    """Parse UCKeyboardLayout binary into Python structures."""
    hdr_fmt, data_ver, feat_off, kbd_count = struct.unpack_from("<HHII", data, 0)
    assert hdr_fmt == 0x1002, f"Unexpected uchr format: 0x{hdr_fmt:04x}"
    assert kbd_count == 1, f"Expected 1 keyboard type header, got {kbd_count}"

    first, last, mod_off, char_off, sr_off, term_off, seq_off = struct.unpack_from("<7I", data, 12)

    # Parse keyMapSet
    cfmt, ksize, tcount = struct.unpack_from("<HHI", data, char_off)
    toffsets = struct.unpack_from(f"<{tcount}I", data, char_off + 8)
    keymaps = []
    for toff in toffsets:
        keys = struct.unpack_from(f"<{ksize}H", data, toff)
        kmap = {}
        for kc, val in enumerate(keys):
            if val in (0xFFFF, 0xFFFE):
                kmap[kc] = ("output", "")
            elif (val & 0xC000) == 0x4000:
                kmap[kc] = ("action", f"a{val & 0x3FFF}")
            elif (val & 0xC000) == 0x8000:
                raise ValueError(f"Unexpected sequence entry at kc={kc}")
            else:
                if val == 0:
                    kmap[kc] = ("output", "")
                else:
                    kmap[kc] = ("output", chr(val))
        keymaps.append(kmap)

    # Parse state records -> actions
    sr_fmt, sr_cnt = struct.unpack_from("<HH", data, sr_off)
    sr_offs = struct.unpack_from(f"<{sr_cnt}I", data, sr_off + 4)
    actions = {}
    for idx, ro in enumerate(sr_offs):
        zc, zn, ec, ef = struct.unpack_from("<4H", data, ro)
        whens = []
        if zc < 0xFFFE and zn == 0:
            whens.append(("none", chr(zc), None))
        elif zc >= 0xFFFE and zn != 0:
            whens.append(("none", None, STATE_NAMES[zn]))
        elif zc < 0xFFFE and zn != 0:
            whens.append(("none", chr(zc), STATE_NAMES[zn]))

        pos = ro + 8
        for _ in range(ec):
            if ef == 1:
                cs, cd = struct.unpack_from("<HH", data, pos)
                pos += 4
                whens.append((STATE_NAMES[cs], chr(cd) if cd < 0xFFFE else "", None))
            else:
                raise ValueError(f"Unsupported state entry format {ef}")
        actions[f"a{idx}"] = whens

    # Parse terminators
    tfmt, tcnt = struct.unpack_from("<HH", data, term_off)
    terms = struct.unpack_from(f"<{tcnt}H", data, term_off + 4)
    terminators = []
    for i, c in enumerate(terms, start=1):
        if c < 0xFFFE:
            terminators.append((STATE_NAMES[i], chr(c)))

    return keymaps, actions, terminators


def apply_uzbek_modifications(keymaps):
    """
    Apply the requested Uzbek Latin modifications on top of Turkish Q:
      - ö (43) -> oʻ / Oʻ  (o + U+02BB)
      - ğ (33) -> gʻ / Gʻ  (g + U+02BB)
      - ç (47) -> ch / Ch (Shift) / CH (CapsLock)
      - ş (41) -> sh / Sh (Shift) / SH (CapsLock)
      - " / é (10, and JIS 93) -> ʼ (U+02BC) / ' (U+0027)
      - ü (30) -> “ (U+201C) / ” (U+201D)
      - i / İ (39) -> ʻ (U+02BB)
      - ı / I (34) -> i (a12) / I (a3)
    Also places ASCII straight double quote " (U+0022) on Shift+Option+10 (previously empty)
    so it remains accessible.
    """
    # Map indices: 0=base/cmd, 1=shift, 2=caps, 3=opt, 4=shift+opt, 5=caps+opt, 6=cmd+opt, 7=ctrl

    # 1. ö (keycode 43) -> oʻ / Oʻ
    keymaps[0][43] = ("output", "o\u02BB")
    keymaps[1][43] = ("output", "O\u02BB")
    keymaps[2][43] = ("output", "O\u02BB")

    # 2. ğ (keycode 33) -> gʻ / Gʻ
    keymaps[0][33] = ("output", "g\u02BB")
    keymaps[1][33] = ("output", "G\u02BB")
    keymaps[2][33] = ("output", "G\u02BB")

    # 3. ç (keycode 47) -> ch / Ch / CH
    keymaps[0][47] = ("output", "ch")
    keymaps[1][47] = ("output", "Ch")
    keymaps[2][47] = ("output", "CH")

    # 4. ş (keycode 41) -> sh / Sh / SH
    keymaps[0][41] = ("output", "sh")
    keymaps[1][41] = ("output", "Sh")
    keymaps[2][41] = ("output", "SH")

    # 5. " / é (keycode 10, plus JIS keycode 93) -> ʼ (U+02BC) / ' (U+0027)
    for kc in (10, 93):
        keymaps[0][kc] = ("output", "\u02BC")
        keymaps[1][kc] = ("output", "'")
        keymaps[2][kc] = ("output", "\u02BC")
    # Preserve ASCII straight double quote " on Shift+Option+10 (previously empty)
    keymaps[4][10] = ("output", '"')

    # 6. ü (keycode 30) -> “ (U+201C) / ” (U+201D)
    keymaps[0][30] = ("output", "\u201C")
    keymaps[1][30] = ("output", "\u201D")
    keymaps[2][30] = ("output", "\u201C")

    # 7. i / İ (keycode 39) -> ʻ (U+02BB)
    keymaps[0][39] = ("output", "\u02BB")
    keymaps[1][39] = ("output", "\u02BB")
    keymaps[2][39] = ("output", "\u02BB")

    # 8. ı / I (keycode 34) -> international i (action a12) / I (action a3, already set)
    keymaps[0][34] = ("action", "a12")
    keymaps[1][34] = ("action", "a3")
    keymaps[2][34] = ("action", "a3")


def render_keylayout_xml(keymaps, actions, terminators) -> str:
    lines = [
        '<?xml version="1.1" encoding="UTF-8"?>',
        '<!DOCTYPE keyboard SYSTEM "file://localhost/System/Library/DTDs/KeyboardLayout.dtd">',
        '<!-- Oʻzbekcha Q keyboard layout based on Apple Turkish Q (Turkish-QWERTY-PC) -->',
        f'<keyboard group="126" id="{LAYOUT_ID}" name="{LAYOUT_NAME}" maxout="4">',
        '    <layouts>',
        '        <layout first="0" last="0" mapSet="trq_uz" modifiers="trq_mods"/>',
        '    </layouts>',
        '    <modifierMap id="trq_mods" defaultIndex="0">',
        '        <keyMapSelect mapIndex="0">',
        '            <modifier keys=""/>',
        '            <modifier keys="command"/>',
        '            <modifier keys="anyShift caps? command"/>',
        '        </keyMapSelect>',
        '        <keyMapSelect mapIndex="1">',
        '            <modifier keys="anyShift caps?"/>',
        '        </keyMapSelect>',
        '        <keyMapSelect mapIndex="2">',
        '            <modifier keys="caps command?"/>',
        '        </keyMapSelect>',
        '        <keyMapSelect mapIndex="3">',
        '            <modifier keys="anyOption"/>',
        '        </keyMapSelect>',
        '        <keyMapSelect mapIndex="4">',
        '            <modifier keys="anyShift caps? anyOption command?"/>',
        '        </keyMapSelect>',
        '        <keyMapSelect mapIndex="5">',
        '            <modifier keys="caps anyOption command?"/>',
        '        </keyMapSelect>',
        '        <keyMapSelect mapIndex="6">',
        '            <modifier keys="anyOption command"/>',
        '        </keyMapSelect>',
        '        <keyMapSelect mapIndex="7">',
        '            <modifier keys="anyShift? caps? anyOption? command? anyControl"/>',
        '        </keyMapSelect>',
        '    </modifierMap>',
        '    <keyMapSet id="trq_uz">',
    ]

    for idx, kmap in enumerate(keymaps):
        lines.append(f'        <keyMap index="{idx}">')
        for kc in sorted(kmap.keys()):
            kind, val = kmap[kc]
            if kind == "action":
                lines.append(f'            <key code="{kc}" action="{val}"/>')
            else:
                lines.append(f'            <key code="{kc}" output="{xml_escape_output(val)}"/>')
        lines.append('        </keyMap>')

    lines.append('    </keyMapSet>')
    lines.append('    <actions>')
    for act_id, whens in actions.items():
        lines.append(f'        <action id="{act_id}">')
        for state, output, next_state in whens:
            attrs = [f'state="{state}"']
            if output is not None:
                attrs.append(f'output="{xml_escape_output(output)}"')
            if next_state is not None:
                attrs.append(f'next="{next_state}"')
            lines.append(f'            <when {" ".join(attrs)}/>')
        lines.append('        </action>')
    lines.append('    </actions>')

    lines.append('    <terminators>')
    for state, output in terminators:
        lines.append(f'        <when state="{state}" output="{xml_escape_output(output)}"/>')
    lines.append('    </terminators>')
    lines.append('</keyboard>')
    lines.append('')
    return "\n".join(lines)


def build_bundle(xml_content: str):
    bundle_dir = WORKSPACE / BUNDLE_NAME
    if bundle_dir.exists():
        shutil.rmtree(bundle_dir)

    contents_dir = bundle_dir / "Contents"
    resources_dir = contents_dir / "Resources"
    resources_dir.mkdir(parents=True, exist_ok=True)

    # Write .keylayout
    keylayout_path = resources_dir / LAYOUT_FILE
    keylayout_path.write_text(xml_content, encoding="utf-8")

    # Copy or generate .icns icon matching .keylayout basename
    icon_src = WORKSPACE / "OzbekchaQ.icns"
    if not icon_src.exists():
        from generate_icon import generate_icon
        generate_icon(icon_src, WORKSPACE / "icon.png")
    shutil.copy2(icon_src, resources_dir / "OzbekchaQ.icns")

    # Write Info.plist
    info_plist = {
        "CFBundleDevelopmentRegion": "uz",
        "CFBundleDisplayName": LAYOUT_NAME,
        "CFBundleIdentifier": BUNDLE_ID,
        "CFBundleInfoDictionaryVersion": "6.0",
        "CFBundleName": LAYOUT_NAME,
        "CFBundlePackageType": "BNDL",
        "CFBundleShortVersionString": "1.0.0",
        "CFBundleVersion": "1.0.0",
        f"KLInfo_{LAYOUT_NAME}": {
            "TISInputSourceID": TIS_INPUT_SOURCE_ID,
            "TISIntendedLanguage": "uz-Latn",
        },
    }
    with open(contents_dir / "Info.plist", "wb") as f:
        plistlib.dump(info_plist, f, sort_keys=True)

    # Localized names
    localizations = {
        "uz": "Oʻzbekcha Q",
        "en": "Uzbek Q",
        "tr": "Özbekçe Q",
        "ru": "Узбекская Q",
    }
    for lang, loc_name in localizations.items():
        lproj = resources_dir / f"{lang}.lproj"
        lproj.mkdir(exist_ok=True)
        (lproj / "InfoPlist.strings").write_text(
            f'"{LAYOUT_NAME}" = "{loc_name}";\n',
            encoding="utf-8",
        )

    # Also write a standalone copy of the .keylayout in workspace root for easy inspection
    (WORKSPACE / LAYOUT_FILE).write_text(xml_content, encoding="utf-8")
    return bundle_dir, keylayout_path


def main():
    uchr_data = dump_turkish_qwerty_pc_uchr()
    base_keymaps, actions, terminators = parse_uchr(uchr_data)

    # Deep copy for diffing
    mod_keymaps = [dict(km) for km in base_keymaps]
    apply_uzbek_modifications(mod_keymaps)

    xml_content = render_keylayout_xml(mod_keymaps, actions, terminators)
    bundle_dir, keylayout_path = build_bundle(xml_content)

    # Validate Info.plist with plutil
    subprocess.run(["plutil", "-lint", str(bundle_dir / "Contents" / "Info.plist")], check=True)

    # Validate .keylayout against Apple's KeyboardLayout.dtd
    # (libxml2/xmllint only supports XML 1.0, so validate a temp copy with XML 1.1 control refs masked)
    import re
    xml_10 = xml_content.replace('version="1.1"', 'version="1.0"', 1)
    xml_10 = re.sub(r"&#x00(?:0[1-8BCEF]|1[0-9A-F]);", "X", xml_10)
    with tempfile.NamedTemporaryFile("w", suffix=".keylayout", encoding="utf-8", delete=False) as tmp:
        tmp.write(xml_10)
        tmp_xml = tmp.name
    try:
        subprocess.run(["xmllint", "--valid", "--noout", tmp_xml], check=True)
    finally:
        os.unlink(tmp_xml)
    print(f"DTD validation passed: {keylayout_path}")

    # Print exact diff vs Turkish-QWERTY-PC
    layer_names = {0: "Normal", 1: "Shift", 2: "CapsLock", 3: "Option", 4: "Shift+Option", 5: "Caps+Option", 6: "Cmd+Option", 7: "Control"}
    print("\nChanges relative to Apple Turkish Q (Turkish-QWERTY-PC):")
    for idx in range(len(base_keymaps)):
        for kc in sorted(base_keymaps[idx].keys()):
            if base_keymaps[idx][kc] != mod_keymaps[idx][kc]:
                old = base_keymaps[idx][kc]
                new = mod_keymaps[idx][kc]
                print(f"  [{layer_names[idx]:12s}] keycode {kc:3d}: {old} -> {new}")

    print(f"\nBuilt bundle: {bundle_dir}")


if __name__ == "__main__":
    main()
