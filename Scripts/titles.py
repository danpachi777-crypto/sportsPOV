"""Transparent typography for the Three.js film and cover."""
import glob
import math
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFilter, ImageFont

out = Path(sys.argv[1])
out.mkdir(exist_ok=True, parents=True)
navy, mint, teal = '#041324', '#4fffd7', '#049c94'
ice = '#f8fcff'


def jp(size, weight=8):
    return ImageFont.truetype(glob.glob(f'/System/Library/Fonts/*角*W{weight}.ttc')[0], size)


def latin(size, index=0):
    return ImageFont.truetype('/System/Library/Fonts/Avenir Next.ttc', size, index)


def slashes(draw, x, y, size):
    # Three small facets echo the clipped edge of the opening label.
    for i, color in enumerate((teal, '#20cdba', mint)):
        u = x + i * size * .44
        draw.polygon([(u, y + size), (u + .36 * size, y),
                      (u + .66 * size, y), (u + .30 * size, y + size)], color)


# Visible pixels start at 108,294 and stay within the action guide.
label = Image.new('RGBA', (1312, 216))
d = ImageDraw.Draw(label)
d.polygon([(34, 28), (1290, 28), (1256, 186), (0, 186)], (4, 19, 36, 240))
d.polygon([(34, 28), (53, 28), (19, 186), (0, 186)], mint)
d.text((331, 109), '背番号7の視点', font=jp(78, 7), anchor='mm', fill=ice)
d.polygon([(649, 28), (974, 28), (940, 186), (615, 186)], mint)
d.text((795, 109), 'CG再現', font=jp(66), anchor='mm', fill=navy)
d.text((1108, 108), 'THREE.JS', font=latin(44), anchor='mm', fill=mint)
label.resize((656, 108), Image.Resampling.LANCZOS).save(out / 'intro.png')

# A localized shade keeps the ground and the far end of the pitch visible.
page = Image.new('RGBA', (1080, 1920))
d = ImageDraw.Draw(page)
for y in range(page.height):
    opacity = .035 + .52 * math.exp(-((y - 923) / 303) ** 2) + .42 * (abs(y - 960) / 960) ** 5
    d.line((0, y, 1080, y), fill=(2, 13, 29, round(255 * opacity)))

# Headline, short caption and signature are a single unit inside a centered square crop.
art = Image.new('RGBA', (900, 600))
d = ImageDraw.Draw(art)
d.polygon([(169, 52), (322, 52), (308, 115), (155, 115)], mint)
d.text((239, 85), 'CG再現', fill=navy, font=jp(32), anchor='mm')
d.text((342, 85), '背番号7の視点', fill=ice, font=jp(43, 7), anchor='lm')
d.line((653, 84, 739, 84), width=3, fill=mint)
slashes(d, 756, 69, 30)
for dx, dy, color in ((1, 12, '#007975'), (1, 6, mint), (0, 0, ice)):
    d.text((451 + dx, 284 + dy), '独走', font=jp(304, 9), anchor='mm', fill=color)
d.text((120, 496), 'S O L O    R U N', fill=mint, font=latin(33, 8), anchor='lm')
d.line((405, 495, 545, 495), width=3, fill=mint)
d.polygon([(569, 465), (758, 465), (745, 525), (556, 525)], navy)
d.text((657, 496), 'THREE.JS', fill=mint, font=latin(31), anchor='mm')

art = art.transform(art.size, Image.Transform.AFFINE, (1, .113, -34, 0, 1, 0),
                    resample=Image.Resampling.BICUBIC).rotate(4, Image.Resampling.BICUBIC)
shadow = Image.new('RGBA', art.size, (0, 9, 22, 0))
shadow.putalpha(art.getchannel('A').filter(ImageFilter.GaussianBlur(12)).point(lambda x: round(x * .7)))
page.alpha_composite(shadow, (93, 642))
page.alpha_composite(art, (90, 630))
page.save(out / 'type.png')
