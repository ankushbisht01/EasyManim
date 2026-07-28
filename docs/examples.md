# Examples Gallery

Here is a collection of algorithmic visualizations built entirely with EasyManim. 

## Sieve of Eratosthenes

This example uses the `array` and `pointer` primitives to smoothly animate finding prime numbers. The `cross_out` action dynamically eliminates non-primes!

```python
from easymanim import Scene

class SieveOfEratosthenes(Scene):
    def build(self):
        title = self.title("Sieve of Eratosthenes")
        self.write(title)
        
        # Instantiate an array; values 2..10 live at indices 0..8
        nums = list(range(2, 11))
        arr = self.array(nums, indices=False)
        self.show(arr, below=title)

        pos = {v: i for i, v in enumerate(nums)}   # value -> index
        ptr = arr.pointer(0, label="p", direction="UP")

        for p in [2, 3]:
            # Highlight the current prime (stateful pointer + mark by index)
            with self.beat(f"Identify prime {p}"):
                arr.move_pointer(ptr, pos[p])
                arr.mark(pos[p], color="success")

            # Cross out its multiples
            with self.beat(f"Cross out multiples of {p}"):
                for multiple in range(p * 2, 11, p):
                    self.cross_out(arr[pos[multiple]], color="danger")
```

## Euclid's Algorithm

This example visualizes a mathematical algorithm side-by-side with its source code. We use `code` to render the script and `highlight_line` to step through the execution visually!

```python
from easymanim import Scene

class EuclidsAlgorithm(Scene):
    def build(self):
        title = self.title("Euclid's Algorithm: GCD(14, 10)")
        self.write(title)
        
        source = """
def gcd(a, b):
    while b != 0:
        a, b = b, a % b
    return a
"""
        code_block = self.code(source, language="python")
        self.show(code_block, at="left", offset=(1.0, 0))
        
        a, b = 14, 10
        vars_array = self.nodes(f"a = {a}", f"b = {b}", layout="column")
        self.show(vars_array, beside=code_block, buff=2.0)
        
        while b != 0:
            with self.beat("Check while loop condition"):
                self.highlight_line(code_block, line=3)
                self.mark(vars_array.part(f"b = {b}"), color="warning")
                
            with self.beat("Update variables"):
                self.highlight_line(code_block, line=4)
                next_a, next_b = b, a % b
                next_vars = self.nodes(f"a = {next_a}", f"b = {next_b}", layout="column")
                next_vars.raw.move_to(vars_array.raw.get_center())
                
                self.morph(vars_array, next_vars, match="replace")
                a, b = next_a, next_b
                vars_array = next_vars
```

## Neural Network Simulation

This example leverages `nodes` and `flow` to connect layers together, demonstrating the immense flexibility of EasyManim's primitives when modeling topologies.

```python
from easymanim import Scene

class NeuralNetwork(Scene):
    def build(self):
        title = self.title("Feedforward Neural Network")
        self.write(title)
        
        # Create Layers
        input_layer = self.nodes("x1", "x2", "x3", layout="column")
        hidden_layer = self.nodes("h1", "h2", layout="column")
        output_layer = self.nodes("y", layout="column")
        
        self.show(input_layer, at="left", offset=(2.0, -1.0))
        self.show(hidden_layer, beside=input_layer, buff=2.5)
        self.show(output_layer, beside=hidden_layer, buff=2.5)
        
        # Draw Connections
        with self.beat("Connect input to hidden"):
            for x in ["x1", "x2", "x3"]:
                for h in ["h1", "h2"]:
                    f = self.flow(input_layer.part(x), hidden_layer.part(h))
                    self.show(f, transition="create", run_time=0.15)
                    
        with self.beat("Connect hidden to output"):
            for h in ["h1", "h2"]:
                f = self.flow(hidden_layer.part(h), output_layer.part("y"))
                self.show(f, transition="create", run_time=0.2)
                
        # Forward Pass Animation
        with self.beat("Input activates"):
            for x in ["x1", "x2", "x3"]:
                self.mark(input_layer.part(x), color="accent")
                
        with self.beat("Hidden layer processes"):
            for h in ["h1", "h2"]:
                self.mark(hidden_layer.part(h), color="warning")
            for x in ["x1", "x2", "x3"]:
                self.dim(input_layer.part(x))
                
        with self.beat("Output activates"):
            self.mark(output_layer.part("y"), color="success")
            for h in ["h1", "h2"]:
                self.dim(hidden_layer.part(h))
```

## Pascal's Triangle

This example showcases the high-level semantic domain primitives available in EasyManim. We use `triangle` to easily layout the data structure, `reveal` to animate it row-by-row, `connect` to semantically bind parts with arrows, and stateful `caption` and `wait("read")` for perfectly paced narration.

```python
from easymanim import Scene

class PascalAPI(Scene):
    def build(self):
        with self.section("Pascal's Triangle API"):
            # 1. State-managed caption
            self.caption("Let's build Pascal's Triangle")
            self.wait("read")
            
            # 2. Triangle Element
            data = [
                [1],
                [1, 1],
                [1, 2, 1],
                [1, 3, 3, 1],
                [1, 4, 6, 4, 1]
            ]
            tri = self.triangle(data, color="text")
            
            # 3. Reveal by row
            self.reveal(tri, by="row", stagger=0.35)
            self.caption("Notice how each number is the sum of the two above it")
            self.wait("read")
            
            # 4. Highlight and connect semantic cells
            self.emphasize(tri.cell(2, 0), tri.cell(2, 1), color="accent")
            self.connect(tri.cell(2, 0), tri.cell(3, 1), color="warning")
            self.connect(tri.cell(2, 1), tri.cell(3, 1), color="warning")
            self.emphasize(tri.cell(3, 1), color="success")
            
            self.caption("1 + 2 = 3")
            self.wait("read")
            
            # 5. Semantic reset
            self.reset(tri.cell(2, 0), tri.cell(2, 1), tri.cell(3, 1))
            self.caption("This pattern holds for the entire triangle.")
            self.wait("read")
```

## Diagram Primitives

Explainer-video vocabulary rather than an algorithm: a labelled box, a stack of
layers, countable resources, a capacity meter, a terminal, and a two-sided
comparison — plus anchors and `travel` tying them together.

```python
class DiagramPrimitives(Scene):
    def build(self):
        source = self.panel(3.0, 1.3, at=(-3.6, 0.5), text="source", stroke="accent")
        sink = self.panel(3.0, 1.3, at=(3.6, 0.5), text="sink", stroke="success")
        self.show(source, sink)

        # anchors: no hand-computed half-widths
        self.show(self.arrow(source.at("right"), sink.at("left"), color="warning"))
        self.emphasize(source["box"], color="warning")   # the frame, not its text

        stack = self.layers(
            [("hardware", "muted"), ("kernel", "accent"), ("your code", "success")],
            at=(-3.4, -1.8), width=4.0, height=0.7,
        )
        self.show(stack)

        # children run bottom-up, so a walk reads as a journey
        pulse = self.dot(stack[0].at("center"), color="danger")
        self.show(pulse)
        self.travel(pulse, [l.at("center") for l in stack.children[1:]], run_time=0.5)
```

Full scene: [`examples/diagram_primitives.py`](https://github.com/) — run it with

```bash
easy render examples/diagram_primitives.py DiagramPrimitives --quality low
```
