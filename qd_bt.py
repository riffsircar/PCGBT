import sys, os, random, copy
import Mario.smb as smb
import py_trees
import numpy as np
from Mario.smb_helper import *
from Mario.smb_library import *
from PIL import Image, ImageDraw, ImageFont

# custom deep copy for py_trees
def clone_tree(node):
    new_node = copy.copy(node)
    # clear py_trees bookkeeping fields
    if hasattr(new_node, "parent"):
        new_node.parent = None
    if hasattr(new_node, "children"):
        new_node.children = []
        for c in getattr(node, "children", []):
            # recursively clone
            new_child = clone_tree(c)
            if hasattr(new_child, "parent"): # clear child's parent before reattaching
                new_child.parent = None
            if hasattr(new_node, "add_child"): # attach
                new_node.add_child(new_child)
            else:
                new_node.children.append(new_child)
    return new_node

def get_children(node):
    ch = getattr(node, 'children', None)
    return list(ch) if ch else []

# preorder
def traverse_nodes(root):
    stack = [root]
    while stack:
        n = stack.pop()
        yield n
        for c in reversed(get_children(n)):
            stack.append(c)

# max depth (root depth = 0)
def tree_depth(root):
    def dfs(n):
        ch = get_children(n)
        if not ch: return 0
        return 1 + max(dfs(c) for c in ch)
    return dfs(root)

def composite_nodes(root): # return all composite nodes 
    return [n for n in traverse_nodes(root) if isinstance(n, py_trees.composites.Composite)]

def selector_ratio(root): # fraction of composite nodes that are selectors
    comps = composite_nodes(root)
    if not comps: return 0.0
    sel = sum(1 for c in comps if isinstance(c, py_trees.composites.Selector))
    return sel / len(comps)

def average_branching(root):
    comps = composite_nodes(root)
    if not comps: return 0.0
    return sum(len(get_children(c)) for c in comps) / len(comps)

def find_parent(root, target):
    for n in traverse_nodes(root):
        ch = get_children(n)
        for c in ch:
            if c is target:
                return n
    return None

def pick_random_composite(root):
    comps = composite_nodes(root)
    if not comps: return None
    return random.choice(comps)


# add new segment as a child of a random composite
def add_random_segment(root):
    r = clone_tree(root)
    parent = pick_random_composite(r)
    if parent is None: return r
    dpk = [key for key in dp.keys() if key != 'I'] # exclude initial segments
    pat = random.choice(dpk)
    node = MarioSegmentNode(f'{pat}_{random.randint(0,99)}', dp[pat])
    parent.add_child(node)
    return r

# remove random child from a random composite
def remove_random_child(root):
    r = clone_tree(root)
    comps = composite_nodes(r)
    comps = [c for c in comps if len(get_children(c))>0]
    if not comps: return r
    parent = random.choice(comps)
    children = get_children(parent)
    idx = random.randrange(len(children))
    parent.children.pop(idx) # remove by altering children list in-place
    return r

# shuffle children of a random composite
def shuffle_children(root):
    r = clone_tree(root)
    parent = pick_random_composite(r)
    if parent is None: return r
    random.shuffle(parent.children)
    return r

# switch sequence to selector and vice-versa
def toggle_composite(root):
    r = clone_tree(root)
    target = pick_random_composite(r)
    if target is None: return r
    # preserve children and name; rebuild node of swapped type
    children = target.children
    name = target.name
    if isinstance(target, py_trees.composites.Selector):
        node = py_trees.composites.Sequence(name)
    else:
        node = py_trees.composites.Selector(name)
    # attach children onto new node
    for c in children:
        node.add_child(c)
    
    parent = find_parent(r, target)  # replace target in parent's child list
    if parent is None: # replacing root: return new as root
        return node
    idx = parent.children.index(target) # find index and replace
    parent.children[idx] = node
    return r

# switch sequence to selector and vice-versa
def toggle_composite_type(root):
    r = clone_tree(root)
    target = pick_random_composite(r)
    if target is None: return r
    # preserve children and name; rebuild node of swapped type
    children = target.children
    name = target.name
    if isinstance(target, py_trees.composites.Selector):
        node = py_trees.composites.Sequence(name)
    else:
        node = py_trees.composites.Selector(name)
    # attach children onto new nodea
    set_children(new, children)
    # replace in parent
    parent = find_parent(r, target)
    # replacing root: return new as root
    if parent is None:
        return node
    # find index and replace
    par_children = get_children(parent)
    for i,c in enumerate(par_children):
        if c is target:
            par_children[i] = new
            set_children(parent, par_children)
            break
    return r


# find parent of node in copy of tree (by object identity)
def find_parent(root, node):
    for n in traverse_nodes(root):
        for c in get_children(n):
            if c is node: return n
    return None

# get all nodes in tree
def get_all_nodes(node):
    nodes = [node]
    if hasattr(node, 'children') and node.children:
        for child in node.children:
            nodes.extend(get_all_nodes(child))
    return nodes

# Crossover: pick a composite in r1 and replace one of its children with a subtree from r2
def crossover(r1, r2):
    a, b = clone_tree(r1), clone_tree(r2)
    comps_a, comps_b = composite_nodes(a), composite_nodes(b)
    if not comps_a or not comps_b: return a
    tar_a = random.choice(comps_a)
    tar_b = random.choice(comps_b)
    # pick a child index in a
    if not tar_a.children: return a
    idx = random.randrange(len(tar_a.children))
    sub = random.choice(list(traverse_nodes(tar_b))) # pick subtree from b to insert (could be composite or leaf)
    sub_copy = clone_tree(sub) # deep-copy again to avoid shared objects
    tar_a.children[idx] = sub_copy
    return a

# add new subtree at random loc
def add_node(root):
    nodes = get_all_nodes(root)
    if nodes:
        composites = [n for n in nodes if isinstance(n, (py_trees.composites.Selector, py_trees.composites.Sequence))]
        if len(composites) > 0:
            parent = random.choice(composites)
            if parent:
                new_child = random_tree(max_depth=2, depth=0)
                parent.add_child(new_child)
    return root

def replace_node(root, old_node, new_node):
    if hasattr(root, 'children') and old_node in root.children:
        idx = root.children.index(old_node)
        root.children[idx] = new_node

# change leaf node to different type
def change_leaf_type(root):
    nodes = get_all_nodes(root)
    leaf_nodes = [n for n in nodes if isinstance(n, (MarioSegmentNode, MarioCheckNode))]
    if leaf_nodes:
        old_node = random.choice(leaf_nodes)
        new_node = random_segment_node() if random.random() < 0.8 else random_check_node()
        replace_node(root, old_node, new_node)
    return root

# swap two children of a composite node
def swap_children(root):
    nodes = get_all_nodes(root)
    composites = [n for n in nodes if isinstance(n, (py_trees.composites.Selector, py_trees.composites.Sequence)) and len(n.children) > 1]
    if composites:
        parent = random.choice(composites)
        i, j = random.sample(range(len(parent.children)), 2)
        parent.children[i], parent.children[j] = parent.children[j], parent.children[i]
    return root

def mutate_tree(node, rate=0.2):
    r = clone_tree(node)
    if random.random() < rate:
        mutation = random.choice([add_node, remove_random_child, change_leaf_type, swap_children])
        r = mutation(r)
    return r

# randomly apply a mutation
def random_mutation(root):
    ops = [add_random_segment, remove_random_child, shuffle_children, toggle_composite]
    op = random.choice(ops)
    print(op)
    return op(root)

# generate random segment node
def random_segment_node():
    pattern = random.choice(list(dp.keys()))
    #return MarioSegmentNode(pattern, dp[pattern])
    return MarioSegmentNode(pattern, pattern)

# generate random check node
def random_check_node():
    checks = [('pp_prob', 'Do PP?'), ('gap_prob', 'Do Gap?')]
    key, name = random.choice(checks)
    return MarioCheckNode(name, key)

# generate random BT
def random_tree(max_depth=4, depth=0, child_range=(2,4)):
    if depth >= max_depth or random.random() < 0.3:
        return random_segment_node()
    
    composite_type = random.choice([py_trees.composites.Selector, py_trees.composites.Sequence])
    name = f"{'Selector' if composite_type == py_trees.composites.Selector else 'Sequence'}-{depth}"
    node = composite_type(name)
    
    num_children = random.randint(1,2)
    for i in range(num_children):
        if i == 0 and composite_type == py_trees.composites.Sequence and random.random() < 0.3:
            child = random_check_node()
        else:
            child = random_tree(max_depth, depth + 1)
        node.add_child(child)
    
    return node

def get_tree_depth(node=None):
    if not hasattr(node, 'children') or not node.children: return 1
    return 1 + max(get_tree_depth(child) for child in node.children)
    
def get_tree_width(node=None):
    if not hasattr(node, 'children') or not node.children: return 0
    max_children = len(node.children)
    child_widths = [get_tree_width(child) for child in node.children]
    return max(max_children, max(child_widths) if child_widths else 0)


def evaluate_tree(root, pp_prob=0.5, gap_prob=0.5):
    bt = py_trees.trees.BehaviourTree(root)
    blackboard = py_trees.blackboard.Client()
    blackboard.register_key(key='x', access=py_trees.common.Access.WRITE)
    blackboard.register_key(key='y', access=py_trees.common.Access.WRITE)
    blackboard.register_key(key='level', access=py_trees.common.Access.WRITE)
    blackboard.register_key(key='pp_prob', access=py_trees.common.Access.WRITE)
    blackboard.register_key(key='gap_prob', access=py_trees.common.Access.WRITE)
    blackboard.pp_prob = pp_prob
    blackboard.gap_prob = gap_prob
    blackboard.x, blackboard.y = 0, 0
    blackboard.level = {}
    
    root.tick_once()
    fitness = len(blackboard.level)
    return fitness



def visualize_archive(archive, rows, cols, cell_size=256):
    font = ImageFont.load_default()
    grid_img = Image.new("RGB", (cols * cell_size + 80, rows * cell_size + 80), "white")
    draw = ImageDraw.Draw(grid_img)

    for (r, c), val in archive.items():
        x0 = c * cell_size + 80
        y0 = (rows - 1 - r) * cell_size  # depth increasing upward
        box = (x0, y0, x0 + cell_size, y0 + cell_size)
        draw.rectangle(box, outline="gray")

        if val is None:
            continue

        tree, fitness = val
        # Render tree directly in current folder
        base = f"cell_{r}_{c}"
        py_trees.display.render_dot_tree(tree, name=base)
        png_path = f"{base}.png"

        if not os.path.exists(png_path):
            continue

        # Paste tree image
        tree_img = Image.open(png_path).convert("RGB")
        tree_img.thumbnail((cell_size - 4, cell_size - 4))
        grid_img.paste(tree_img, (x0 + 2, y0 + 2))

        # Fitness label
        draw.text((x0 + 5, y0 + cell_size - 15), f"fit={fitness:.1f}", fill="black", font=font)

    # Axis labels
    draw.text((80 + (cols * cell_size) // 2 - 30, rows * cell_size + 10), "Tree Width", fill="black", font=font)
    draw.text((5, (rows * cell_size) // 2 - 30), "Tree Depth", fill="black", font=font)

    # Grid lines
    for r in range(rows + 1):
        y = r * cell_size
        draw.line([(80, y), (80 + cols * cell_size, y)], fill="gray", width=1)
    for c in range(cols + 1):
        x = c * cell_size + 80
        draw.line([(x, 0), (x, rows * cell_size)], fill="gray", width=1)

    out_path = "archive_grid.png"
    grid_img.save(out_path)

def map_elites(iters=1000, pop_size=10, rows=5, cols=5):
    # init archive
    archive = {}
    for r in range(rows):
        for c in range(cols):
            archive[(r,c)] = None

    # init & assign pop
    init_pop = []
    for _ in range(pop_size):
        #root = smb.create_stub()
        #root = random_mutation(root)
        #root = add_random_segment(root)
        root = random_tree(max_depth=2, child_range=(1,2))
        #py_trees.display.render_dot_tree(root, name='init_tree')
        init_pop.append(root)
    
    for i, tree in enumerate(init_pop):
        #py_trees.display.render_dot_tree(tree, name=f'init_tree_{i}')
        fitness = evaluate_tree(tree)
        
        depth, width = get_tree_depth(tree), get_tree_width(tree)
        print(i, fitness, depth, width)
        #fit, feats, tre = evaluate_tree(tree)

        if depth in range(rows) and width in range(cols):
            if archive[(depth,width)] is not None:
                curr_tree, curr_fit = archive[(depth,width)]
                if fitness > curr_fit: archive[(depth,width)] = (tree, fitness)
            else:
                archive[(depth,width)] = (tree, fitness)

    for k, v in archive.items():
        print(k, v)

    # run map-elites
    for i in range(iters):
        if i % 1000 == 0: print(i)
        valid = [c for c in archive.keys() if archive[c] is not None]
        c1, c2 = random.sample(valid, 2)
        p1, p2 = archive[c1][0], archive[c2][0]
        f1, f2 = archive[c1][1], archive[c2][1]
        # py_trees.display.render_dot_tree(p1, name='p1')
        # py_trees.display.render_dot_tree(p2, name='p2')
        child = crossover(p1, p2)
        child = mutate_tree(child, 0.75)
        #py_trees.display.render_dot_tree(child, name='child')
        fitness = evaluate_tree(child)
        depth, width = get_tree_depth(child), get_tree_width(child)
        if depth in range(rows) and width in range(cols):
            if archive[(depth,width)] is not None:
                curr_tree, curr_fit = archive[(depth,width)]
                if fitness > curr_fit: archive[(depth,width)] = (child, fitness)
            else:
                archive[(depth,width)] = (child, fitness)
        #print(child, fitness, depth, width)

    for k, v in archive.items():
        print(k, v)

    visualize_archive(archive, rows, cols)
map_elites(iters=100000)



