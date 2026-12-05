#!/usr/bin/env python3
"""Export installation icons from an opaque, square generated/approved master.

Technical resizing only. The caller must check maskable safe-area composition.
Requires Pillow; does not install dependencies or overwrite the source.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageOps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    args = parser.parse_args()
    with Image.open(args.source) as original:
        image = ImageOps.exif_transpose(original).convert('RGBA')
    if image.width != image.height or image.width < 1024:
        parser.error('Le master doit être carré et mesurer au moins 1024 × 1024 px.')
    if image.getchannel('A').getextrema() != (255, 255):
        parser.error('Le master doit avoir un fond entièrement opaque.')
    if args.source.resolve().parent == args.destination.resolve():
        parser.error('Conserver le master source dans un dossier distinct des exports.')
    args.destination.mkdir(parents=True, exist_ok=True)
    image = image.convert('RGB')
    sizes = {'icon-1024.png': 1024, 'icon-192.png': 192,
             'icon-512.png': 512, 'icon-maskable-512.png': 512,
             'apple-touch-icon.png': 180, 'favicon-32.png': 32,
             'favicon-16.png': 16}
    for name, size in sizes.items():
        image.resize((size, size), Image.Resampling.LANCZOS).save(
            args.destination / name, optimize=True)
    image.resize((48, 48), Image.Resampling.LANCZOS).save(
        args.destination / 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)])
    print(f'{len(sizes) + 1} icônes exportées vers {args.destination}')


if __name__ == '__main__':
    main()
