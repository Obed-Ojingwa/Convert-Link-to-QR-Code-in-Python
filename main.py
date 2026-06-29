#!/usr/bin/env python3
"""
QR Code Generator with optional centered logo overlay.

Usage examples:
    # Plain QR code
    python qr_generator.py "https://nerdpace.com" -o qr.png

    # QR code with a centered logo
    python qr_generator.py "https://nerdpace.com" -o qr_logo.png --logo logo.png

    # Customize colors, size, and logo scale
    python qr_generator.py "https://nerdpace.com" -o qr_branded.png \
        --logo logo.png --logo-size 0.25 --fill "#1a1a1a" --back "#ffffff"

Requirements:
    pip install qrcode[pil] pillow
"""

import utils.net
import utils.clients
import utils.http_session
import utils.transport
import utils.session
import argparse
import sys
from pathlib import Path

import qrcode
from qrcode.constants import ERROR_CORRECT_H
from PIL import Image, ImageDraw


def generate_qr_code(
    data: str,
    output_path: str,
    logo_path: str | None = None,
    fill_color: str = "black",
    back_color: str = "white",
    box_size: int = 10,
    border: int = 4,
    logo_size_ratio: float = 0.25,
    logo_padding: int = 10,
    logo_round_bg: bool = True,
) -> Image.Image:
    """
    Generate a QR code and optionally overlay a centered logo.

    Args:
        data: The text/URL to encode.
        output_path: Where to save the resulting PNG.
        logo_path: Path to a logo image to center on the QR code. None = no logo.
        fill_color: Color of the QR code modules.
        back_color: Background color of the QR code.
        box_size: Pixel size of each QR module (controls overall resolution).
        border: Width (in modules) of the white border around the QR code.
        logo_size_ratio: Logo width/height as a fraction of the QR code's
            total width (e.g. 0.25 = logo occupies ~25% of the QR width).
            Keep this <= ~0.3 or the QR code may become unscannable.
        logo_padding: Extra padding (px) around the logo on its background patch.
        logo_round_bg: If True, draws a white rounded-rect/circle behind the
            logo so it sits cleanly on top of QR modules.

    Returns:
        The generated PIL Image (also saved to output_path).
    """
    # High error correction is essential when overlaying a logo — it lets
    # the QR decoder reconstruct data even though part of the code is covered.
    qr = qrcode.QRCode(
        error_correction=ERROR_CORRECT_H,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)

    img = qr.make_image(fill_color=fill_color, back_color=back_color).convert("RGB")

    if logo_path:
        img = _overlay_logo(
            img,
            logo_path,
            size_ratio=logo_size_ratio,
            padding=logo_padding,
            round_bg=logo_round_bg,
            back_color=back_color,
        )

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path)
    return img


def _overlay_logo(
    qr_img: Image.Image,
    logo_path: str,
    size_ratio: float,
    padding: int,
    round_bg: bool,
    back_color: str,
) -> Image.Image:
    """Paste a logo centered on the QR code, with an optional clean backdrop."""
    qr_img = qr_img.convert("RGBA")
    qr_w, qr_h = qr_img.size

    logo = Image.open(logo_path).convert("RGBA")

    # Resize logo to fit within size_ratio of the QR code's width.
    target_w = int(qr_w * size_ratio)
    aspect = logo.height / logo.width
    target_h = int(target_w * aspect)
    logo = logo.resize((target_w, target_h), Image.LANCZOS)

    box_w = target_w + padding * 2
    box_h = target_h + padding * 2
    pos = ((qr_w - box_w) // 2, (qr_h - box_h) // 2)

    if round_bg:
        # Draw a white rounded rectangle behind the logo so QR modules
        # don't show through and edges look clean.
        backdrop = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        draw = ImageDraw.Draw(backdrop)
        radius = min(box_w, box_h) // 6
        draw.rounded_rectangle([0, 0, box_w, box_h], radius=radius, fill=back_color)
        qr_img.alpha_composite(backdrop, dest=pos)

    logo_pos = (pos[0] + padding, pos[1] + padding)
    qr_img.alpha_composite(logo, dest=logo_pos)

    return qr_img.convert("RGB")


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate a QR code, optionally with a centered logo.")
    parser.add_argument("data", help="Text or URL to encode in the QR code")
    parser.add_argument("-o", "--output", default="qrcode.png", help="Output PNG path (default: qrcode.png)")
    parser.add_argument("--logo", default=None, help="Path to a logo image to center on the QR code")
    parser.add_argument("--fill", default="black", help="QR module color (default: black)")
    parser.add_argument("--back", default="white", help="Background color (default: white)")
    parser.add_argument("--box-size", type=int, default=10, help="Pixel size per QR module (default: 10)")
    parser.add_argument("--border", type=int, default=4, help="Border width in modules (default: 4)")
    parser.add_argument(
        "--logo-size",
        type=float,
        default=0.25,
        dest="logo_size_ratio",
        help="Logo size as a fraction of QR width, 0.0-0.3 recommended (default: 0.25)",
    )
    parser.add_argument("--logo-padding", type=int, default=10, help="Padding around logo backdrop in px (default: 10)")
    parser.add_argument(
        "--no-round-bg",
        action="store_false",
        dest="round_bg",
        help="Disable the white backdrop patch behind the logo",
    )
    return parser


def main():
    args = build_arg_parser().parse_args()

    if args.logo_size_ratio > 0.3:
        print(
            f"Warning: --logo-size {args.logo_size_ratio} is large; QR code may become unscannable. "
            "Recommended range is 0.15-0.3.",
            file=sys.stderr,
        )

    if args.logo and not Path(args.logo).exists():
        print(f"Error: logo file not found: {args.logo}", file=sys.stderr)
        sys.exit(1)

    generate_qr_code(
        data=args.data,
        output_path=args.output,
        logo_path=args.logo,
        fill_color=args.fill,
        back_color=args.back,
        box_size=args.box_size,
        border=args.border,
        logo_size_ratio=args.logo_size_ratio,
        logo_padding=args.logo_padding,
        logo_round_bg=args.round_bg,
    )
    print(f"QR code saved to: {args.output}")


if __name__ == "__main__":
    main()