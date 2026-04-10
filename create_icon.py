#!/usr/bin/env python3
"""
Create a simple icon for Smart Oral Station
"""
from PIL import Image, ImageDraw, ImageFont
import os

# Create a 256x256 icon
size = (256, 256)
img = Image.new('RGB', size, color='#0174EF')  # Blue background

# Draw
draw = ImageDraw.Draw(img)

# Draw a tooth shape
tooth_color = 'white'

# Simple tooth outline (simplified)
points = [
    (128, 60),   # top center
    (100, 80),   # top left
    (90, 120),   # left side
    (95, 160),   # bottom left root
    (115, 200),  # left root bottom
    (128, 180),  # center between roots
    (141, 200),  # right root bottom
    (161, 160),  # bottom right root
    (166, 120),  # right side
    (156, 80),   # top right
    (128, 60),   # back to top
]

draw.polygon(points, fill=tooth_color, outline='#333333', width=3)

# Draw a small medical cross
cross_color = '#00AEF0'
# Horizontal bar
draw.rectangle([110, 95, 146, 105], fill=cross_color)
# Vertical bar
draw.rectangle([123, 82, 133, 118], fill=cross_color)

# Save
output_path = '/home/ferng/Project/smart_oral_station/icon.png'
img.save(output_path)
print(f"✅ Icon created: {output_path}")
