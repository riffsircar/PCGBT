import sys, os
sys.path.append('..')
sys.path.append(os.path.dirname(__file__))
import py_trees
from smb_library import *
from smb_helper import *

def select_pp_se():
	root = py_trees.composites.Selector('PP or SE')
	check_pp = py_trees.composites.Sequence('Check PP')
	do_pp = MarioCheckNode('Do Path-Pipe?','pp_prob')
	pp1 = MarioSegmentNode('Paths and Pipes', ['P','|'])
	pp2 = MarioSegmentNode('Paths and Pipes', ['P','|'])
	check_pp.add_child(do_pp)
	check_pp.add_child(pp1)
	check_pp.add_child(pp2)
	se = py_trees.composites.Sequence('SE')
	se1 = MarioSegmentNode('Stairs and Enemies', ['S','E'])
	se2 = MarioSegmentNode('Stairs and Enemies', ['S','E'])
	se.add_child(se1)
	se.add_child(se2)
	root.add_child(check_pp)
	root.add_child(se)
	return root

def select_gap_valley():
	root = py_trees.composites.Selector('G or V')
	check_gap = py_trees.composites.Sequence('Check Gap')
	val = py_trees.composites.Sequence('Valleys')
	do_gap = MarioCheckNode('Do Gap?', 'gap_prob')
	g1 = MarioSegmentNode('Gaps',['G'])
	g2 = MarioSegmentNode('Gaps',['G'])
	val1 = MarioSegmentNode('Valleys', ['V'])
	val2 = MarioSegmentNode('Valleys', ['V'])
	check_gap.add_child(do_gap)
	check_gap.add_child(g1)
	check_gap.add_child(g2)
	val.add_child(val1)
	val.add_child(val2)
	root.add_child(check_gap)
	root.add_child(val)
	return root

def create_generator_root():
	root = py_trees.composites.Sequence(name='SMB Level')
	init = MarioSegmentNode('Initial', ['I'])
	pp_se = select_pp_se()
	root.add_child(init)
	root.add_child(pp_se)
	gv = select_gap_valley()
	root.add_child(gv)
	return root

def create_stub():
	root = py_trees.composites.Sequence(name='SMB Level')
	pattern = random.choice(list(dp.keys()))
	init = MarioSegmentNode(pattern, dp[pattern])
	root.add_child(init)
	#print(init.pattern)
	return root


def is_start():
	root = py_trees.composites.Selector('Started?')
	check = CheckStart('CheckStart')
	start = GenerateSegment('Start')
	root.add_child(check)
	root.add_child(start)
	return root

def generate_more():
	root = py_trees.composites.Selector('Generate More?')
	check = CheckNumSegments('CheckNumSegments')
	segment = GenerateSegment('Generate Segment')
	root.add_child(check)
	root.add_child(segment)
	return root

def generate_loop(num=10, weights=None, name='smb_loop'):
	if weights is None:
		weights = {'E': 1, 'G': 1, 'V': 1, 'P': 1, 'S': 1, '|': 1}
	root = py_trees.composites.Sequence('SMB Level')
	blackboard = py_trees.blackboard.Client()
	blackboard.register_key(key='x',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='y',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='level',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='generated',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='num_segments',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='started',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='prev',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='weights',access=py_trees.common.Access.WRITE)
	blackboard.started = False
	blackboard.prev = None
	blackboard.weights = weights
	blackboard.generated = 0
	blackboard.num_segments = num
	blackboard.x, blackboard.y = 0, 0
	blackboard.level = {}
	start = is_start()
	more = generate_more()
	root.add_child(start)
	root.add_child(more)
	max_ticks, ticks = num * 20, 0
	py_trees.display.render_dot_tree(root, name=name + '_tree')
	while blackboard.generated < blackboard.num_segments and ticks < max_ticks:
		root.tick_once()
		ticks += 1
	if ticks >= max_ticks: print(f'Warning: Gave up after {ticks} ticks with {blackboard.generated} generated segments.')
	level_to_image(blackboard.level, name, 'smb')


def generate(pp_prob=0.5, gap_prob=0.5, name='smb_level'):
	root = create_generator_root()
	bt = py_trees.trees.BehaviourTree(root)
	blackboard = py_trees.blackboard.Client()
	blackboard.register_key(key='x',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='y',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='level',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='pp_prob',access=py_trees.common.Access.WRITE)
	blackboard.register_key(key='gap_prob',access=py_trees.common.Access.WRITE)
	blackboard.pp_prob = pp_prob
	blackboard.gap_prob = gap_prob
	blackboard.x, blackboard.y = 0, 0
	blackboard.level = {}
	root.tick_once()
	level_to_image(blackboard.level, name, 'smb')
	py_trees.display.render_dot_tree(root, name=name + '_tree')

if __name__ == '__main__':
	generate()