#!/usr/bin/env python3
"""
Simple script to generate extension icons using PIL/Pillow.
Run: pip install Pillow && python generate_icons.py
"""

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:
    print("Pillow not installed. Install it with: pip install Pillow")
    exit(1)

def create_icon(size):
    """Create a simple icon with gradient background and 'T' text."""

    # Create image with transparent background
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Draw rounded rectangle with purple gradient (simplified to solid color)
    draw.rounded_rectangle(
        [(0, 0), (size, size)],
        radius=size // 5,
        fill=(102, 126, 234, 255)  # #667eea
    )

    # Draw 'T' text
    try:
        # Try to use a nice font
        font_size = int(size * 0.6)
        font = ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", font_size)
    except:
        # Fallback to default font
        font = ImageFont.load_default()

    text = "T"

    # Get text bounding box for centering
    bbox = draw.textbbox((0, 0), text, font=font)
    text_width = bbox[2] - bbox[0]
    text_height = bbox[3] - bbox[1]

    # Center the text
    x = (size - text_width) // 2 - bbox[0]
    y = (size - text_height) // 2 - bbox[1]

    # Draw white text
    draw.text((x, y), text, fill=(255, 255, 255, 255), font=font)

    return img

if __name__ == "__main__":
    sizes = [16, 48, 128]

    for size in sizes:
        icon = create_icon(size)
        filename = f"icon{size}.png"
        icon.save(filename)
        print(f"✓ Created {filename}")

    print("\nAll icons generated successfully!")
