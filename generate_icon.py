#!/usr/bin/env python3
"""
Generates a crisp macOS .icns icon (and 512px PNG preview) for Oʻzbekcha Q (Uzbek Latin Q):
Uzbek azure badge with bold "UZ" and Uzbekistan tricolor accent ribbon.
Uses macOS native AppKit/CoreGraphics via Swift and iconutil (zero external deps).
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parent

SWIFT_RENDERER = r'''
import AppKit
import CoreGraphics
import Foundation

let args = CommandLine.arguments
guard args.count == 2 else {
    fputs("Usage: script <out_iconset_dir>\n", stderr)
    exit(1)
}
let outDir = URL(fileURLWithPath: args[1], isDirectory: true)

let text = "UZ"
let topColor: (CGFloat, CGFloat, CGFloat) = (0.00, 0.67, 0.78)        // #00ABC7
let bottomColor: (CGFloat, CGFloat, CGFloat) = (0.00, 0.43, 0.58)     // #006E94
let stripeTopColor: (CGFloat, CGFloat, CGFloat) = (1.0, 1.0, 1.0)     // White
let stripeBottomColor: (CGFloat, CGFloat, CGFloat) = (0.12, 0.71, 0.23) // #1EB53A
let redColor: (CGFloat, CGFloat, CGFloat) = (0.81, 0.07, 0.15)        // #CE1126

let sizes: [(String, Int)] = [
    ("icon_16x16.png", 16),
    ("icon_16x16@2x.png", 32),
    ("icon_32x32.png", 32),
    ("icon_32x32@2x.png", 64),
    ("icon_128x128.png", 128),
    ("icon_128x128@2x.png", 256),
    ("icon_256x256.png", 256),
    ("icon_256x256@2x.png", 512),
    ("icon_512x512.png", 512),
    ("icon_512x512@2x.png", 1024),
]

func renderIcon(px: Int) -> Data? {
    let s = CGFloat(px)
    guard let rep = NSBitmapImageRep(
        bitmapDataPlanes: nil,
        pixelsWide: px,
        pixelsHigh: px,
        bitsPerSample: 8,
        samplesPerPixel: 4,
        hasAlpha: true,
        isPlanar: false,
        colorSpaceName: .deviceRGB,
        bytesPerRow: 0,
        bitsPerPixel: 0
    ) else { return nil }

    NSGraphicsContext.saveGraphicsState()
    guard let nsCtx = NSGraphicsContext(bitmapImageRep: rep) else { return nil }
    NSGraphicsContext.current = nsCtx
    let ctx = nsCtx.cgContext
    ctx.setAllowsAntialiasing(true)
    ctx.setShouldAntialias(true)
    ctx.interpolationQuality = .high
    ctx.clear(CGRect(x: 0, y: 0, width: s, height: s))

    let pad = s * 0.055
    let rect = CGRect(x: pad, y: pad, width: s - 2 * pad, height: s - 2 * pad)
    let radius = rect.width * 0.22
    let clipPath = CGPath(roundedRect: rect, cornerWidth: radius, cornerHeight: radius, transform: nil)

    if px >= 64 {
        ctx.saveGState()
        ctx.setShadow(offset: CGSize(width: 0, height: -s * 0.015), blur: s * 0.03, color: CGColor(red: 0, green: 0, blue: 0, alpha: 0.25))
        ctx.addPath(clipPath)
        ctx.setFillColor(CGColor(red: bottomColor.0, green: bottomColor.1, blue: bottomColor.2, alpha: 1.0))
        ctx.fillPath()
        ctx.restoreGState()
    }

    ctx.saveGState()
    ctx.addPath(clipPath)
    ctx.clip()

    let colorSpace = CGColorSpaceCreateDeviceRGB()
    let colors = [
        CGColor(red: bottomColor.0, green: bottomColor.1, blue: bottomColor.2, alpha: 1.0),
        CGColor(red: topColor.0, green: topColor.1, blue: topColor.2, alpha: 1.0),
    ] as CFArray
    if let grad = CGGradient(colorsSpace: colorSpace, colors: colors, locations: [0.0, 1.0]) {
        ctx.drawLinearGradient(grad, start: CGPoint(x: rect.midX, y: rect.minY), end: CGPoint(x: rect.midX, y: rect.maxY), options: [])
    }

    let ribbonH = rect.height * 0.20
    let redH = max(1.0, rect.height * 0.025)
    let bottomBandH = (ribbonH - 2 * redH) * 0.55
    let midBandH = (ribbonH - 2 * redH) * 0.45

    var y = rect.minY
    ctx.setFillColor(CGColor(red: stripeBottomColor.0, green: stripeBottomColor.1, blue: stripeBottomColor.2, alpha: 1.0))
    ctx.fill(CGRect(x: rect.minX, y: y, width: rect.width, height: bottomBandH))
    y += bottomBandH

    ctx.setFillColor(CGColor(red: redColor.0, green: redColor.1, blue: redColor.2, alpha: 1.0))
    ctx.fill(CGRect(x: rect.minX, y: y, width: rect.width, height: redH))
    y += redH

    ctx.setFillColor(CGColor(red: stripeTopColor.0, green: stripeTopColor.1, blue: stripeTopColor.2, alpha: 0.96))
    ctx.fill(CGRect(x: rect.minX, y: y, width: rect.width, height: midBandH))
    y += midBandH

    ctx.setFillColor(CGColor(red: redColor.0, green: redColor.1, blue: redColor.2, alpha: 1.0))
    ctx.fill(CGRect(x: rect.minX, y: y, width: rect.width, height: redH))

    let sheenColors = [
        CGColor(red: 1, green: 1, blue: 1, alpha: 0.0),
        CGColor(red: 1, green: 1, blue: 1, alpha: 0.16),
    ] as CFArray
    if let sheen = CGGradient(colorsSpace: colorSpace, colors: sheenColors, locations: [0.0, 1.0]) {
        ctx.drawLinearGradient(sheen, start: CGPoint(x: rect.midX, y: rect.midY), end: CGPoint(x: rect.midX, y: rect.maxY), options: [])
    }

    let textAreaY = rect.minY + ribbonH
    let textAreaH = rect.height - ribbonH
    let font = NSFont.systemFont(ofSize: rect.width * 0.49, weight: .heavy)
    let para = NSMutableParagraphStyle()
    para.alignment = .center

    let shadow = NSShadow()
    shadow.shadowColor = NSColor(calibratedWhite: 0.0, alpha: 0.28)
    shadow.shadowOffset = NSSize(width: 0, height: -max(0.5, s * 0.014))
    shadow.shadowBlurRadius = max(0.5, s * 0.022)

    let attrs: [NSAttributedString.Key: Any] = [
        .font: font,
        .foregroundColor: NSColor.white,
        .paragraphStyle: para,
        .shadow: shadow,
        .kern: -rect.width * 0.015,
    ]
    let attrStr = NSAttributedString(string: text, attributes: attrs)
    let strSize = attrStr.size()
    let yNudge: CGFloat = -rect.height * 0.070
    let drawRect = CGRect(
        x: rect.minX + (rect.width - strSize.width) / 2.0,
        y: textAreaY + (textAreaH - strSize.height) / 2.0 + yNudge,
        width: strSize.width,
        height: strSize.height
    )
    attrStr.draw(in: drawRect)
    ctx.restoreGState()

    ctx.addPath(clipPath)
    ctx.setStrokeColor(CGColor(red: 1, green: 1, blue: 1, alpha: 0.22))
    ctx.setLineWidth(max(1.0, s * 0.016))
    ctx.strokePath()

    NSGraphicsContext.restoreGraphicsState()
    return rep.representation(using: .png, properties: [:])
}

try FileManager.default.createDirectory(at: outDir, withIntermediateDirectories: true)
for (filename, px) in sizes {
    guard let pngData = renderIcon(px: px) else {
        fputs("Failed to render \(filename)\n", stderr)
        exit(1)
    }
    try pngData.write(to: outDir.appendingPathComponent(filename))
}
'''


def generate_icon(icns_dest: Path, png_preview_dest: Path | None = None):
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        swift_file = tmp / "render_icon.swift"
        swift_file.write_text(SWIFT_RENDERER, encoding="utf-8")
        iconset_dir = tmp / "OzbekchaQ.iconset"

        subprocess.run(["swift", str(swift_file), str(iconset_dir)], check=True)
        icns_dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["iconutil", "-c", "icns", str(iconset_dir), "-o", str(icns_dest)], check=True)

        if png_preview_dest is not None:
            png_preview_dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(iconset_dir / "icon_256x256@2x.png", png_preview_dest)


def main():
    generate_icon(WORKSPACE / "OzbekchaQ.icns", WORKSPACE / "icon.png")
    print("Generated OzbekchaQ.icns and icon.png")


if __name__ == "__main__":
    main()
