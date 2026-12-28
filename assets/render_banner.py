"""Regenerate the optional README diagram using Pillow and DejaVu Sans."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

W, H = 1440, 500
im = Image.new("RGB", (W, H), "#101826")
d = ImageDraw.Draw(im)
fontdir = Path("/usr/share/fonts/truetype/dejavu")
def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    try:
        return ImageFont.truetype(str(fontdir / name), size)
    except OSError:
        return ImageFont.truetype(name, size)

def txt(x, y, text, size, color="#eef4fa", bold=False):
    d.text((x,y), text, font=font(size,bold), fill=color)

def box(x,y,w,h,title,subtitle,color):
    d.rounded_rectangle((x,y,x+w,y+h), radius=18, fill="#1c2a3a", outline=color, width=2)
    d.rectangle((x+1,y+20,x+7,y+h-20), fill=color)
    txt(x+23,y+18,title,26,"#f1f5f9",True)
    txt(x+23,y+57,subtitle,19,"#b8c7d9")

def arrow(x1,y1,x2,y2):
    d.line((x1,y1,x2,y2),fill="#8296ab",width=4)
    d.polygon([(x2,y2),(x2-12,y2-8),(x2-12,y2+8)],fill="#8296ab")

# Architecture graphic: no logos, external assets, or decorative claims.
d.rounded_rectangle((28,28,W-28,H-28),radius=30,outline="#2d4054",width=2)
txt(62,55,"START HERE",58,"#f4f8fb",True)
txt(65,131,"Portable operating system for AI work",26,"#8bdccc",True)
txt(65,174,"One authoritative workspace. Any compatible assistant.",22,"#b8c7d9")
box(65,242,233,119,"01  Rules","Intent + boundaries","#8bdccc")
box(333,242,258,119,"02  Context","Relevant playbooks","#8bdccc")
box(626,242,257,119,"03  Registry","Tasks + ownership","#eab887")
box(918,242,452,119,"04  Evidence + handoff","Verified work + next action","#eab887")
for x in (298,591,883): arrow(x+5,301,x+30,301)
d.line((65,397,1370,397),fill="#33465a",width=2)
txt(65,419,"OPTIONAL CAPABILITIES",18,"#8bdccc",True)
txt(345,415,"Chat  /  Files  /  Git  /  Sheets  /  Composio  /  Worker  /  Agents",24,"#e6edf5")
im.save(Path(__file__).with_name("architecture.png"), optimize=True)
