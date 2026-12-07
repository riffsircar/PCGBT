import sys, os
sys.path.append(os.path.dirname(__file__))
from py_trees import *
from smb_library import *
from tile_images import *
import random

SOLID = set('X#SQ?<>[]Bb')
dp = {
	'E': ['E1','E2','E3','E4','R','GE','RR'],
	'G': ['G1','GM','GP','GE','GV'],
	'V': ['V','VP','VN','VE','VR','GV'],
	'P': ['P2','P3','RR'],
	'S': ['SU','SD','SVN','SVE','SVG'],
	'|': ['VP','GP'],
	'I': ['I']
}

def get_solid_rows(chunk, col):
	rows = []
	for r in range(len(chunk)-1):
		t, tb = chunk[r][col], chunk[r+1][col]
		if t not in SOLID and tb in SOLID: rows.append(r)
	return rows

def compare(s1,s2,hd=4,vd=4):
	width = len(s1[0])
	exits, entries = [], []
	for d in range(hd+1):
		c = width - 1 - d
		for r in get_solid_rows(s1,c): exits.append((d,r))
		c = d
		for r in get_solid_rows(s2,c): entries.append((d,r))

	for xd, xr in exits:
		for ed, er in entries:
			gap = xd + ed
			vert = xr - er
			if gap <= hd and vert <= vd: return True
	return False


def sample_pattern(p):
	levels = []
	for pat in patterns:
		if pat.startswith(p):
			levels.extend(patterns[pat])
	level = random.choice(levels)
	return chunks[level]

def sample_pattern_groups(pats,prev=None,exact=False):
	levels = []
	#print('pats: ', pats)
	for key, chunk_pat in chunk_pats.items():
		#print(key, chunk_pat)
		for pat in pats:
			if not exact:
				if any(p in chunk_pat for p in dp.get(pat, [pat])):
					levels.append(key)
			else:
				if all(p in chunk_pat for p in dp.get(pat, [pat])):
					levels.append(key)
	random.shuffle(levels)
	# level = random.choice(levels)
	for l in levels:
		if not prev or compare(prev, chunks[l]):
			return chunks[l]
	# return chunks[level]
	return None

def get_pipe_levels():
	levels = []
	for pat in patterns:
		if pat == 'VP' or pat == 'GP':
			levels.extend(patterns[pat])
	return levels

class MarioSegmentNode(behaviour.Behaviour):
	def __init__(self,name,pattern):
		super().__init__(name=name)
		self.blackboard = self.attach_blackboard_client(name=name)
		self.blackboard.register_key(key='x',access=common.Access.WRITE)
		self.blackboard.register_key(key='y',access=common.Access.WRITE)
		self.blackboard.register_key(key='level',access=common.Access.WRITE)
		self.pattern = pattern
	
	def update(self):
		level = sample_pattern_groups(self.pattern)
		self.blackboard.level[(self.blackboard.x,self.blackboard.y)] = level
		self.blackboard.x += 1
		return common.Status.SUCCESS

class GenerateSegment(behaviour.Behaviour):
	def __init__(self, name, weights=None):
		super().__init__(name=name)
		self.weights = weights
		self.blackboard = self.attach_blackboard_client(name=name)
		self.blackboard.register_key(key='x',access=common.Access.WRITE)
		self.blackboard.register_key(key='y',access=common.Access.WRITE)
		self.blackboard.register_key(key='level',access=common.Access.WRITE)
		self.blackboard.register_key(key='prev',access=common.Access.WRITE)
		self.blackboard.register_key(key='pat',access=common.Access.WRITE)
		self.blackboard.register_key(key='generated',access=common.Access.WRITE)
		self.blackboard.register_key(key='started',access=common.Access.WRITE)
		self.blackboard.register_key(key='weights',access=common.Access.WRITE)
	
	def get_pattern(self):
		if not self.blackboard.started: return 'I'
		weights = self.weights if self.weights is not None else self.blackboard.weights
		#weights = list(self.blackboard.weights.values())
		#pats = list(self.blackboard.weights.keys())
		pats = list(weights.keys())
		return random.choices(pats, weights=list(weights.values()))[0]

	def update(self):
		pat = self.get_pattern()
		level = sample_pattern_groups(pat, self.blackboard.prev)
		if level is None:
			return common.Status.FAILURE
		self.blackboard.prev = level
		self.blackboard.pat = pat
		self.blackboard.level[(self.blackboard.x,self.blackboard.y)] = level
		self.blackboard.x += 1
		self.blackboard.generated += 1
		self.blackboard.started = True
		return common.Status.SUCCESS

class CheckStart(behaviour.Behaviour):
	def __init__(self,name):
		super().__init__(name=name)
		self.blackboard = self.attach_blackboard_client(name=name)
		self.blackboard.register_key(key='started',access=common.Access.READ)
		
	def update(self):
		if self.blackboard.started:
			return common.Status.SUCCESS
		return common.Status.FAILURE

class CheckNumSegments(behaviour.Behaviour):
	def __init__(self,name):
		super().__init__(name=name)
		self.blackboard = self.attach_blackboard_client(name=name)
		self.blackboard.register_key(key='num_segments',access=common.Access.READ)
		self.blackboard.register_key(key='generated',access=common.Access.READ)
		
	def update(self):
		if self.blackboard.generated < self.blackboard.num_segments:
			return common.Status.FAILURE
		return common.Status.SUCCESS

class MarioCheckNode(behaviour.Behaviour):
	#def __init__(self,name,node_key):
	def __init__(self,name,prob):
		super().__init__(name=name)
		self.blackboard = self.attach_blackboard_client(name=name)
		self.blackboard.register_key(key='x',access=common.Access.WRITE)
		self.blackboard.register_key(key='y',access=common.Access.WRITE)
		self.blackboard.register_key(key='level',access=common.Access.WRITE)
		# self.blackboard.register_key(key=node_key,access=common.Access.READ)
		# self.node_key = node_key
		if isinstance(prob, str):
			self.blackboard.register_key(key=prob,access=common.Access.READ)
		self.prob = prob


	def update(self):
		# key_val = self.blackboard.get(self.node_key)
		# if random.random() < key_val:
		# 	return common.Status.SUCCESS
		# return common.Status.FAILURE
		prob = self.blackboard.get(self.prob) if isinstance(self.prob, str) else self.prob
		if random.random() < prob:
			return common.Status.SUCCESS
		return common.Status.FAILURE