"""Sub-texel structures for Skara's source-registered material bake.

Coordinates are in original art pixels. Colour variations sit inside the
source materials and can be attenuated independently of the silhouette.
"""
import numpy as np


LUMA = np.array([.2126, .7152, .0722], dtype=np.float32)


def unit(value):
    return np.clip(value, 0, 1)


def phase(i, j, seed):
    """A stable per-cell phase, independent of the resolution or frame."""
    value = np.sin(i * 127.1 + j * 311.7 + seed * 74.7) * 43758.5453
    return value - np.floor(value)


def cells(u, v, seed):
    """Irregular cells with a narrow contact seam and quieter interiors."""
    i, j = np.floor(u), np.floor(v)
    nearest = np.full_like(u, 8)
    next_nearest = np.full_like(u, 8)
    pigment = np.zeros_like(u)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = i + dx, j + dy
            grain = phase(cx, cy, seed)
            sx = cx + .13 + .74 * grain
            sy = cy + .13 + .74 * phase(cx, cy, seed + 3)
            distance = np.hypot(u - sx, v - sy)
            pigment = np.where(distance < nearest, grain, pigment)
            next_nearest = np.minimum(next_nearest, np.maximum(nearest, distance))
            nearest = np.minimum(nearest, distance)
    seam = unit(1 - (next_nearest - nearest) / .17)
    face = unit(1 - nearest * 1.65)
    return face * (.55 + pigment * .45) - seam * .66 + (pigment - .5) * .36


def fibres(across, along):
    """Broken, slightly warped strands with adjacent grooves."""
    track = across + .18 * np.sin(along * 1.25 + across * .78)
    track += .16 * np.sin(along * .49 - across * 1.61)
    stripe = np.sin(track * 6.283185)
    interruption = .55 + .45 * np.sin(along * 2.0 + np.sin(across * 2.4))
    return (np.maximum(stripe, 0)**3 - np.maximum(-stripe, 0)**2 * .65) * interruption


def leaves(x, y, scale, seed):
    """Scatter elliptical blades with a central crease and broken tips."""
    u, v = x / scale, y / scale
    i, j = np.floor(u), np.floor(v)
    signal = np.zeros_like(u)
    weight = np.zeros_like(u)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx, cy = i + ox, j + oy
            choice = phase(cx, cy, seed)
            dx = u - (cx + .16 + .68 * choice)
            dy = v - (cy + .16 + .68 * phase(cx, cy, seed+5))
            angle = (phase(cx, cy, seed+9) - .5) * 3.6
            along = dx * np.sin(angle) + dy * np.cos(angle)
            across = dx * np.cos(angle) - dy * np.sin(angle)
            width = .15 - np.minimum(.11, abs(along) * .17)
            body = unit((1 - (along/.53)**2 - (across/width)**2) * 3)
            rib = unit(1 - abs(across) / .045) * body
            shade = body * (.21 + .65 * choice + np.clip(across * 2.8, -.25, .25)) + rib * .38
            signal = np.where(body > weight, shade, signal)
            weight = np.maximum(weight, body)
    return signal - .21


def water(x, y, foam=False):
    """Break up reflecting crests with short curved wavelets."""
    phase_y = y * (1.64 if foam else 1.86) + .76 * np.sin(x * .69 + y * .39)
    phase_y += .39 * np.sin(x * 1.43 - y * .35)
    wave = np.sin(phase_y * 2.2)
    fragment = unit(.51 + np.sin(x * 1.17 + y * .77) * .57)
    return (np.maximum(wave, 0)**4 - .45 * np.maximum(-wave, 0)**2) * fragment


def ground(rgb, coverage, form, family, seed):
    y, x = np.indices(coverage.shape, dtype=np.float32)
    x *= 44 / coverage.shape[1]
    y *= 44 / coverage.shape[0]
    if form == 'slope':
        # TexMaps are stored in map UV. Convert to the same projected axes
        # used to draw blades and stratification on the flat land art.
        x, y = (x-y) * .5, (x+y) * .5

    r, g, b = np.moveaxis(rgb, 2, 0)
    luma = rgb @ LUMA
    if family == 'water':
        wave = water(x, y)
        weight = unit((b-r-8)/60)
        detail = (9 * wave - .35) * weight
        return detail[:, :, None] * [.32, .86, 1.32], detail[:, :, None] * [.18, .44, .67]
    if family == 'wood':
        # Grain follows the two map axes, without introducing new board seams.
        direction = 1 if seed in (0x0406, 0x0407) else -1
        along, across = (x + direction*y) * .8, (y - direction*x) * 1.1
        detail = 11 * fibres(across, along) * unit((luma-19)/35)
        return detail[:, :, None] * [1.14,.89,.63], detail[:, :, None] * [.38,.30,.21]
    if family == 'stone':
        detail = 13 * cells(x/2.1, y/1.65, seed) * unit((luma-22)/42)
        return detail[:, :, None] * [1,.98,.91], detail[:, :, None] * [.47,.46,.42]

    vegetation = unit((g-r-3)/14)*unit((g-b-7)/19)
    if family == 'forest':
        # Warm leaf litter and green shoots share the original pigment
        # patches. Litter should stay amber even on tiles touching green turf.
        vegetation = np.maximum(vegetation, unit((g-b-10)/38)*.66)
    blade = leaves(x, y, 2.1, seed) * vegetation
    tuft = leaves(x, y, 3.25, seed) * vegetation
    dirt = (1-vegetation) * unit((luma-12)/26)
    gravel = cells(x/1.55, y/1.3, seed) * dirt
    if family == 'furrows':
        gravel += .25 * cells((x+y)/3.1, (y-x)/2.2, seed + 11) * dirt
    strata = fibres(x*.77 + y*.39, y*.49) * dirt
    near = (14*gravel + (7 if family == 'dirt' else 2.0)*strata)[:, :, None] * [1,.92,.78]
    near += (16*blade + 11*tuft)[:, :, None] * [1.23,1.08,.41]
    far = (6*gravel)[:, :, None] * [1,.92,.78] + (19*tuft)[:, :, None] * [1.23,1.08,.41]
    return near, far


def static_family(name, material):
    if name in ('water', 'waterfall', 'whirlpool', 'bloody water'):
        return 'water'
    if name == 'stump':
        return 'stump'
    if material == 'foliage' or any(word in name for word in ('flower', 'mushroom', 'grass', 'needles')):
        return 'leaf'
    if any(word in name for word in ('torch', 'lantern', 'brazier', 'candle', 'candelabra', 'fireplace', 'forge', 'spark', 'moongate')):
        return 'emitter'
    if any(word in name for word in ('crystal', 'bottle', 'potion', 'gem', 'diamond', 'ruby', 'tourmaline', 'citrine', 'goblet')):
        return 'glass'
    if any(word in name for word in ('cloth','carpet','blanket','pillow','mat','leather','tunic','bandage','hide','bed')):
        return 'textile'
    if any(word in name for word in ('straw', 'hay','thatch')):
        return 'straw'
    if material in ('wood', 'plaster') or any(word in name for word in (
        'tree', 'log', 'crate', 'table', 'chair', 'counter', 'banister', 'fence', 'signpost',
        'bookcase', 'dresser', 'bow', 'harp', 'barrel', 'wooden')):
        return 'timber'
    if material == 'metal' or any(word in name for word in ('armor','metal','weapon','sword','anvil','ingot','dagger','scissors','pewter')):
        return 'metal'
    if material in ('stone', 'slate', 'roof') or any(word in name for word in ('wall','battlement','block','rock','grave','slate')):
        return 'mineral'
    if any(word in name for word in ('book','scroll','paper')):
        return 'paper'
    return 'organic'


def static(rgb, coverage, family, axis, bounds, seed):
    yy, xx = np.indices(coverage.shape, dtype=np.float32)
    x, y = (xx + .5) / 4, (yy + .5) / 4
    r, g, b = np.moveaxis(rgb, 2, 0)
    luma = rgb @ LUMA
    lit = unit((luma - 12) / 43)
    if family in ('timber', 'stump', 'straw'):
        slope = .36 if axis == 'x' else -.36
        if family == 'straw':
            slope = -.72 if axis == 'x' else .72
        cx = (bounds[0] + bounds[2]) * .5
        if family == 'stump':
            # Grain runs vertically below the cut, then bends down the
            # outward-splayed roots. The cut itself gets growth rings.
            spread = 1 + .034 * np.maximum(y - bounds[1] - 16, 0)
            cross = (x-cx) / spread + .12*y
        else:
            cross = x + y*slope
        groove = fibres(cross * (1.06 if family != 'straw' else 1.6), y*.48)
        detail = groove * (17 if family == 'stump' else 12)
        if family == 'stump':
            left, top, right, bottom = bounds
            rx = (right-left)*.30
            ry = rx*.45
            cy = top + ry*1.22
            radius = np.hypot((x-cx)/rx, (y-cy)/ry)
            cap = unit((1.21-radius)*3.7) * unit((luma-43)/43)
            rings = np.sin(radius*23 + np.sin((x-cx)*.89+(y-cy)*.55)*.70)
            rings = 18*np.maximum(rings,0)**2 - 12*np.maximum(-rings,0)**2
            detail = detail*(1-cap) + rings*cap
        colour = [1.2,.91,.62]
    elif family == 'leaf':
        detail = leaves(x, y, 1.74, seed)*20 + leaves(x,y,2.85,seed+4)*7
        colour = [.87,1.15,.47]
    elif family in ('water', 'emitter', 'glass', 'metal'):
        if family == 'water':
            crest = unit((luma - 34) / 79)
            detail = water(y*.78+x*.48, x*.74-y*.46, True)*(9+crest*18)
            colour = [.57,.82,1.1]
        else:
            lit_glass = unit((r-b-25)/89) * unit((g-50)/110) if family=='emitter' else unit((luma-48)/112)
            edge = fibres((x+y*.18)*1.42, y*.66)
            facets = cells((x+y*.29)/2,(y-x*.32)/2.6,seed)
            if family == 'emitter':
                # Follow each frame's bright core. Keep the narrow grooves on
                # the surrounding housing and the brightest flame tips quiet.
                facets = water(x,y) * unit((235-luma)/55)
            detail = ((9 if family=='metal' else 12)*edge*(1-lit_glass) + 16*facets*lit_glass)
            colour = [1,.95,.82]
    elif family in ('textile', 'paper'):
        spin = .40 if axis == 'x' else -.40
        u, v = x+spin*y, y-spin*x
        weave = np.sin(u*6.1) * np.sin(v*5.7)
        detail = (5*weave + 8*fibres(u*1.2,v*.95)) if family=='textile' else 7*fibres(u*1.3,v)
        colour = [1,.96,.88]
    else:
        if family == 'mineral':
            detail = 14*cells((x+y*.27)/1.85,(y-x*.23)/1.48,seed)
        else:
            detail = 10*cells(x/1.38,y/1.57,seed) + 4*leaves(x,y,1.8,seed+3)
        colour = [1.04,1,.87]
    return (detail*lit*coverage)[:, :, None] * colour
