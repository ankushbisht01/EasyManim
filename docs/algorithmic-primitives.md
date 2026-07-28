# Algorithmic Primitives

EasyManim ships with an extensible component system. Out of the box, we provide primitives specifically designed to make it easy to create beautiful algorithmic walkthroughs (like Sieve of Eratosthenes, Euclid's Algorithm, or Neural Networks).

## Elements

### `array`
Neatly structures sequences of values as side-by-side cells. Returns a state-aware `SequenceElement` which tracks internal array state and provides a suite of high-level array operations (e.g. `swap`, `insert`, `compare`).
```python
arr = self.array([5, 3, 8, 4, 2], indices=True)
self.show(arr)

# Stateful algorithmic operations
arr.compare(0, 1)
arr.swap(0, 1)          # Visually exchanges cells and updates state
arr.mark(1, "success")  # Emphasizes cell at index 1
```

Cells are addressable by integer index (`arr[0]`) and the array reports its
length (`len(arr)`), so the scene body reads like the algorithm:
```python
for i in range(len(arr)):
    for j in range(len(arr) - 1 - i):
        arr.compare(j, j + 1)
        if arr.value(j) > arr.value(j + 1):
            arr.swap(j, j + 1)
    arr.mark(len(arr) - 1 - i, "success")
```

### Sequence Operations (`SequenceElement`, `GridElement`, `GraphElement`)
All structure elements (like `array`, `nodes`, `triangle`, `matrix`, `tree`) now inherit from a state-aware `StatefulElement` and support the following operations natively:
- `.compare(i, j)`: Emphasizes two items for comparison.
- `.swap(i, j)`: Morphs the physical objects exchanging their position and updates underlying state.
- `.set(i, v)`: Visually relabels the item and updates underlying value.
- `.mark(i, color)`: Emphasizes the specific item with a color.
- `.value(i)`: Retrieves the current value of the underlying state.
- `.pointer(i, label, direction)`: Instantiates a labeled pointer directed at an item.
- `.move_pointer(ptr, i)`: Smoothly morphs a pointer to point at a new item.

**Indices:**
- For 1D structures (`array`, `nodes`), use integer or string indices.
- For 2D structures (`matrix`, `triangle`), use `(r, c)` tuples.
- For Graph structures (`tree`), use the string name of the node.

**Note:** `SequenceElement` (1D structures) additionally supports `.insert(i, v)` and `.delete(i)`.


### `code`
Wraps Manim's native code visualizer to display properly scaled source code natively in scenes.
```python
source = """
def gcd(a, b):
    while b != 0:
        a, b = b, a % b
    return a
"""
code_block = self.code(source, language="python")
self.show(code_block)
```

### `nodes`
Quickly defines an arbitrary sequence of interconnected, labeled shape nodes. Useful for graphs or layers of a neural network.
```python
hidden_layer = self.nodes("h1", "h2", layout="column")
self.show(hidden_layer)
```

### `pointer`
Positions a labeled directional arrow pointing at an element. The `pointer`
element takes the **target element** first, then a `label` and a `direction`
vector:
```python
ptr = self.pointer(arr[0], label="i = 0", direction=[0, 1, 0])
self.show(ptr)
```
For sequences, prefer the stateful `arr.pointer(...)` / `arr.move_pointer(...)`
methods, which take an **index** and a `"UP"`/`"DOWN"` direction and keep the
pointer in sync as the array changes:
```python
p = arr.pointer(0, label="j", direction="UP")
arr.move_pointer(p, 2)
```

### `flow`
Instantiates transition arrows natively mapping from a source component to a target component. Used extensively for node connections.
```python
connection = self.flow(input_layer.part("x1"), hidden_layer.part("h1"))
self.show(connection)
```

---

## Diagram Primitives

The vocabulary explainer videos reach for over and over. Each returns a group
whose pieces stay addressable, so a later beat can recolour one layer or
highlight one line of output.

### `panel`
A labelled box: a machine, a component, a layer. Parts: `box`, `label`, `sub`.
```python
cpu = self.panel(3.0, 1.3, at=(-3, 0), text="CPU", sub="16 cores", stroke="accent")
self.show(cpu)
self.emphasize(cpu["box"], color="warning")   # the frame, not its text
```

### `layers`
A layer cake built **bottom-up** — a stack, a pipeline, an OSI model. `at` is
the centre of the bottom layer, and `children` come back bottom-up, so walking
them follows the direction data actually travels.
```python
stack = self.layers(
    [("hardware", "muted"), ("kernel", "accent"), ("your code", "success")],
    at=(-3.4, -1.8), width=4.0, height=0.7,
)
self.show(stack)
self.emphasize(stack[1]["box"], color="warning")   # the kernel layer
```

### `units`
`count` small squares in a grid — cores, gigabytes, servers, seats. A countable
quantity reads far better as things you can count than as a number. Children
are sliceable.
```python
cores = self.units(16, cols=8, at=(-3.6, 1.0))
self.show(cores)
self.emphasize(*cores.children[:5], color="success")   # the five this VM took
```

### `meter`
A capacity bar: an outline plus the slot cells that fill it. Parts: `frame`,
plus each cell by index.
```python
cap = self.meter(10, filled=8, at=(3, 1))
self.show(cap)
self.emphasize(cap["9"], color="danger")     # the one that overflowed
```

### `terminal`
A terminal window with left-aligned monospaced output. Each entry is a line or
`(line, colour)`; lines are addressable by index.
```python
term = self.terminal([
    ("$ uname -a", "text"),
    ("Darwin  arm64", "warning"),
], at=(0, 1), width=7.0, title="shell")
self.show(term)
self.highlight(term["1"], color="warning")
```

### `comparison`
Back-to-back bars: two things measured on the same criteria, as
`[(criterion, left_fraction, right_fraction), ...]` with fractions in 0..1.
Labels sit in a centre gutter and bars grow outward, so lengths are compared
against a shared spine rather than a shared baseline.
```python
chart = self.comparison([
    ("instruction set", 0.45, 0.85),
    ("power draw", 0.50, 0.82),
], at=(0, 0.7))
self.show(chart)
```

### `travel`
Move an element through a list of points, one hop at a time — the workhorse for
showing a request cross a stack. Each hop reads as a distinct step, rather than
one slide gliding past everything in between.
```python
pulse = self.dot(stack[0].at("center"), color="danger")
self.show(pulse)
self.travel(pulse, [layer.at("center") for layer in stack.children[1:]], run_time=0.5)
```

See `examples/diagram_primitives.py` for all of these in one scene.

---

## Actions

### `cross_out`
Draws an animated 'X' over an item — and **returns the mark**, so it can be
hidden again later.
```python
mark = self.cross_out(arr[3], color="danger")
...
self.hide(mark)
```

### `mark`
Colors or highlights a specific element for emphasis in algorithmic selection.
```python
self.mark(arr[2], color="accent")
```

### `highlight_line`
Animates changing focus cleanly across multi-line source code elements.
```python
self.highlight_line(code_block, line=3)
```

### `connect`
Natively calculates edge boundaries and binds an Arrow between two elements without manually guessing offsets.
```python
self.connect(node_a, node_b, color="warning")
```

### `reveal`
Gracefully animates structured elements iteratively.
```python
self.reveal(triangle_elem, by="row", stagger=0.35)
```

### `reset`
Acts as a semantic alias to emphasize elements back to the base `text` color.
```python
self.reset(node_a, node_b)
```

---

## Geometry Primitives
Basic shapes are **Scene verbs** that resolve theme color names and take an
optional `at=(x, y)` coordinate. Full signatures live in the
[Scene API → Geometry Verbs](scene-api.md) page.
```python
self.show(self.rect(2.0, 1.0, at=(-3, 0), stroke="accent"))
self.show(self.circle(radius=1.5, fill="success"))   # circle is a registered element
self.show(self.dot((1, 1), color="accent"))          # dot requires a coordinate
self.show(self.line((-2, 0), (2, 0), color="warning"))
self.show(self.arrow((0, 0), (1, 1), color="danger"))
```

---

## Domains

Domains offer specialized structures tailored to specific fields, like Data Structures or Machine Learning.

### `triangle` (Data Structures)
Constructs a staggered grid layout out of nested lists. Returns a `TriangleElement` that supports `.cell(r, i)` and `.row(r)` addressability natively.
```python
data = [[1], [1, 1], [1, 2, 1]]
tri = self.triangle(data, color="text")
self.reveal(tri, by="row")
self.emphasize(tri.cell(1, 0), tri.cell(1, 1), color="warning")
```

### `stack` (Data Structures)
A LIFO stack drawn as a vertical column (item 0 at the bottom). Verbs:
`push(v)`, `pop()`, `peek()`, `is_empty()`.
```python
st = self.stack([3, 7])
self.show(st)
st.push(9)          # grows upward
top = st.pop()      # removes and returns the top value
st.peek()           # emphasizes the current top
```

### `queue` (Data Structures)
A FIFO queue drawn as a horizontal row (front on the left). Verbs:
`enqueue(v)`, `dequeue()`, `front()`, `back()`, `is_empty()`.
```python
q = self.queue([1, 2, 3])
self.show(q)
q.enqueue(4)        # added at the back
first = q.dequeue() # removed from the front
q.front()           # emphasizes the front value
```

> `stack` and `queue` are `SequenceElement` subclasses, so they also inherit
> `compare`, `swap`, `value`, and `pointer`.

### `matrix`, `vector`, `vector_plane` (Linear Algebra)
Constructs 2D matrices and continuous vector planes.
```python
# Create a 2D matrix (returns a GridElement)
mat = self.matrix([[1, 2], [3, 4]])
self.show(mat)
mat.swap((0, 0), (1, 1))

# Vector and Plane
plane = self.vector_plane(x_range=(-5, 5, 1), y_range=(-5, 5, 1))
vec = self.vector([2, 1, 0], color="accent", label="v")
self.show(plane)
self.show(vec)
```

**Transforming space.** The `plane()`, `basis()`, and `transform_space()`
Scene verbs let you warp the whole grid (and ride vectors along) under a matrix —
the canonical "linear transformation" visual:
```python
grid = self.plane()
i, j = self.basis()          # i-hat (green), j-hat (red)
v = self.vector([-1, 2], color="warning")
self.show(grid, i, j, v)
self.transform_space([[1, -1], [1, 1]], grid, i, j, v)
```
See [Scene API → Linear Algebra Verbs](scene-api.md) for details.

### `venn_diagram`, `normal_distribution` (Probability)
Specialized probability visuals.
```python
venn = self.venn_diagram("A", "B", "C")
self.show(venn)

curve = self.normal_distribution(0, 1)   # mu, sigma
self.show(curve)
```

### `axes` (Calculus)
A coordinate system whose verbs read like the math they draw. `self.axes(...)`
returns an `AxesElement`; each verb returns a normal `Element` you can `show`,
`emphasize`, or `morph`.

| Verb | Draws |
|---|---|
| `ax.plot(fn, color=, x_range=)` | the graph of a function |
| `ax.area(fn, (a, b), color=, opacity=)` | the shaded area under the curve (the integral) |
| `ax.riemann(fn, (a, b), n=, color=)` | `n` Riemann rectangles approximating the area |
| `ax.tangent(fn, x0, color=, length=)` | the tangent line at `x0` (the derivative as a slope) |
| `ax.point(x, y, color=)` | a dot at a coordinate |

```python
ax = self.axes(x_range=(0, 5, 1), y_range=(0, 5, 1))
self.show(ax)

f = lambda x: 4 - 0.3 * (x - 2.5) ** 2
self.show(ax.plot(f, color="accent"))

# approximate the area, then refine toward the integral
rects = ax.riemann(f, (1, 4), n=4, color="warning")
self.show(rects)
self.morph(rects, ax.riemann(f, (1, 4), n=30, color="warning"))
self.morph(rects, ax.area(f, (1, 4), color="success"))

# the derivative at a point
self.show(ax.tangent(f, x0=3, color="danger"))
```

### `nodes`, `tree`, `flow` (Graphs / ADA)
Constructs graphs and nodes for graph algorithms.
```python
# Create nodes (returns a SequenceElement)
node_list = self.nodes("A", "B", "C", layout="row")
self.show(node_list)

# Create a tree (returns a GraphElement)
graph = self.tree([("A", "B"), ("A", "C")])
self.show(graph)
graph.mark("B", "success")

# Directed edge between any elements
link = self.flow(node_list[0], node_list[1], label="weight: 5")
self.show(link)
```

### `caption`
Behaves as a stateful slot at the bottom of the screen. Automatically manages transitions (fading out the old caption when a new one is set).
```python
self.caption("Let's look at this data structure.")
self.wait("read") # Pauses based on word count!
```
