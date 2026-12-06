"""Verify Home Assistant local icons in both densities."""
from pathlib import Path
from PIL import Image


def test_icons():
    brand = Path("custom_components/awtrix_blueprint_migrator/brand")
    for name, size in (("icon.png", 256), ("icon@2x.png", 512)):
        with Image.open(brand / name) as icon:
            assert icon.format == "PNG"
            assert icon.size == (size, size)
            icon.verify()
