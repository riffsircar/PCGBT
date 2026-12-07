import sys, os
sys.path.append('..')
sys.path.append(os.path.dirname(__file__))
from py_trees import *
from met_library import *
import random
from PIL import Image

OPEN = set('-+B')
DOORS = set('D()')

def compare(s1, s2, vert=False):
	open_tiles = OPEN if vert else OPEN | DOORS
	for a, b in zip(s1, s2):
		if a in open_tiles and b in open_tiles:
			return True
	return False

def sample_met(d, prev_lev, prev_dr):
    if d == 'DR':
        d = 'UDR'
    if d == 'DLR':
        d = 'UDLR'
    if d == 'U':
        d = 'UD'
    levels = list(dirs[d])
    if not prev_lev:
        return chunks[random.choice(levels)]

    prev_cols = [''.join(col) for col in zip(*prev_lev)]
    prev_top = prev_lev[0]
    prev_bottom = prev_lev[-1]
    prev_right = prev_cols[-1]

    while len(levels) > 0:
        idx = random.choice(levels)
        level = chunks[idx]
        cols = [''.join(col) for col in zip(*level)]
        top = level[0]
        bottom = level[-1]
        left = cols[0]
        if prev_dr in ['LR', 'UR', 'DR']:
            if compare(prev_right, left):
                return level
        elif prev_dr in ['UL', 'UD_U']:
            if compare(prev_top, bottom, True):
                return level
        elif prev_dr in ['DL', 'UD_D']:
            if compare(prev_bottom, top, True):
                return level
        else:
            return level
        levels.remove(idx)
    return None