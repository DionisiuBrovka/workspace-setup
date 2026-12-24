"""Build the Fuzzel icon theme from the installed FiraCode Nerd Font."""
from pathlib import Path
import subprocess
from gi.repository import Gio
from PIL import Image, ImageDraw, ImageFont

theme = Path.home()/'.local/share/icons/FiraNiri'
folder = theme/'36x36/apps'
folder.mkdir(exist_ok=True, parents=True)
font = ImageFont.truetype(subprocess.check_output(
    ['fc-match','-f','%{file}','FiraCode Nerd Font'],text=True), 96)
assert font.getname()[0] == 'FiraCode Nerd Font'
groups = {
    '':'Alacritty foot kitty org.gnome.Ptyxis io.unfinished_works.odytty',
    '':'opencode helix', '':'handy', '':'com.google.Chrome',
    '':'firefox', '':'org.telegram.desktop', '':'org.blender.Blender',
    '':'com.orcaslicer.OrcaSlicer', '':'org.godotengine.Godot',
    '':'libreoffice-calc', '':'libreoffice-impress', '':'libreoffice-writer',
    '':'nvidia-settings virt-viewer org.gnome.Connections',
    '':'virt-manager org.gnome.Boxes', '':'vial ibus org.gnome.Tecla',
    '':'org.fedoraproject.MediaWriter', '':'org.freedesktop.MalcontentControl',
    '':'org.gnome.Calculator', '':'org.gnome.Calendar', '':'org.gnome.Characters org.gnome.font-viewer',
    '':'gnome-color-manager', '':'org.gnome.Contacts', '':'org.gnome.Decibels',
    '':'org.gnome.DiskUtility', '':'org.gnome.Logs', '':'org.gnome.Loupe',
    '':'org.gnome.Maps', '':'org.gnome.Nautilus', '':'org.gnome.Papers',
    '':'org.gnome.Showtime', '':'org.videolan.vlc', '':'org.gnome.SimpleScan',
    '':'org.gnome.Snapshot', '':'org.gnome.Software', '':'org.gnome.SystemMonitor',
    '':'org.gnome.TextEditor', '':'org.gnome.Weather', '':'org.gnome.baobab',
    '':'org.gnome.clocks', '':'rygel', '':'org.gnome.Settings org.gnome.tweaks',
}
icons = {name:g for g,names in groups.items() for name in names.split()}
for app in Gio.AppInfo.get_all():
    name = app.get_string('Icon')
    if name and '/' not in name:
        icons.setdefault(name,'' if 'Settings' in name else '')
for name,glyph in icons.items():
    img = Image.new('L',(320,320))
    ImageDraw.Draw(img).text((160,160),glyph,font=font,fill=255,anchor='mm')
    assert img.getbbox() and bytes(font.getmask(glyph)) != bytes(font.getmask(chr(0x10ffff))), glyph
    img = img.crop(img.getbbox())
    img.thumbnail((23,23),Image.Resampling.LANCZOS)
    icon = Image.new('RGBA',(36,36),(143,240,164,0))
    alpha = Image.new('L',icon.size)
    alpha.paste(img,((36-img.width)//2,(36-img.height)//2))
    icon.putalpha(alpha)
    icon.save(folder/(name+'.png'))
(theme/'index.theme').write_text("""[Icon Theme]
Name=FiraNiri
Comment=FiraCode Nerd Font for Fuzzel
Directories=36x36/apps

[36x36/apps]
Size=36
Type=Scalable
MinSize=8
MaxSize=128
Context=Applications
""")
print(len(icons),'icons')
