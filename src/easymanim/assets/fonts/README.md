# Bundled fonts

Drop `.ttf` / `.otf` files here and they are registered with Manim/Pango at
import (see `easymanim/fonts.py`), so a theme's faces render identically on
every machine instead of depending on what happens to be installed.

Recommended, if you add any:

- **one sans** for prose and labels (set `Theme.font`)
- **one legible monospace** for machine speech only — terminals, code,
  addresses (set `Theme.mono_font`)

Monospace used as a general body style is what reads as "unevenly spaced";
keep it for things the machine says.

The directory ships empty. With no bundled fonts, EasyManim falls back to the
system's fonts and *warns* (rather than silently substituting) when a theme
names a face that is not available.
