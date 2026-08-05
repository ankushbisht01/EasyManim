# Extending EasyManim

The question every framework eventually faces: *what happens when my domain
isn't covered?* In EasyManim the answer is **not** "go back to raw Manim in
your scene," and it is **not** "wait for us to add fifty more verbs" — that
road just rebuilds Manim. There are three rungs, and most domains stop at the
first.

## The ladder

| Rung | When | Cost |
|---|---|---|
| **1. `diagram`** | The domain is *things and relationships* — most are | Zero code |
| **2. A plugin** | The domain needs a genuinely new visual noun | One file |
| **3. Raw Manim** | One-off flourish inside a plugin | Contained |

### Rung 1: model it as data

Immunology, monetary policy, compiler passes, food webs, org charts, protocol
handshakes — none are built in, and none need to be:

```python
cascade = self.diagram(
    {"apc": "Antigen-presenting cell", "helper": "Helper T cell", "b": "B cell"},
    [("apc", "helper", "presents"), ("helper", "b", "activates")],
    layout="tree",     # or auto, grid, circle, spring, row
)
self.show(cascade, at="center")
self.ripple(cascade)                  # nodes are children: the wave sweeps them
self.spotlight(cascade["b"])          # every node stays addressable
```

Layout is automatic, nodes are addressable by key, and the entire verb
grammar applies — because the verbs describe *film*, not subject matter. See
[`examples/unseen_domain.py`](https://github.com/ankushbisht01/EasyManim/blob/main/examples/unseen_domain.py)
for three domains the library has never heard of.

This is also the best shape for LLM authoring: a node/edge list is *data*,
which models emit reliably, rather than choreography, which they don't.

### Rung 2: write a plugin

When the domain needs a real new noun — a Feynman diagram, a Smith chart, a
circuit — add it once and it becomes as first-class as anything built in.

## The one-file plugin

Scaffold it:

```bash
easy new element orbit        # → orbit_element.py
easy new action shockwave     # → shockwave_action.py
```

Which gives you the pattern:

```python
from easymanim import Element, Scene, element


@element("orbit")
def orbit_element(scene: Scene, *, name: str | None = None) -> Element:
    """A body circling a centre — planets, electrons, load balancers."""
    circle = scene.adapter.make_circle(
        radius=1.6,
        fill_color="",
        stroke_color=scene.theme.colors.accent,
    )
    body = scene.adapter.make_dot((1.6, 0.0), radius=0.12, color=scene.theme.colors.warning)
    return Element(
        raw=scene.adapter.make_group([circle, body]),
        kind="orbit",
        name=name,
        parts={"path": circle, "body": body},
    )
```

Import the module anywhere before the scene builds, and every scene gains the
verb:

```python
import orbit_element  # registers on import

class Electrons(Scene):
    def build(self):
        atom = self.orbit()
        self.show(atom, at="center")
```

Three things make this the intended path rather than a workaround:

1. **Raw Manim belongs inside plugins.** Use `scene.adapter.make_*` helpers
   where they exist (theme-aware, and your plugin keeps working under
   `easy check`'s dry run), or `scene.manim.<Anything>` for full Manim.
   Either way the mess is contained behind a name.
2. **Your plugin is documented automatically.** `easy prompt` generates its
   API card from the live registry, so a freshly registered element shows up
   in the next card — including the card you hand to an LLM. New domain in
   the morning, LLM fluent in it by the afternoon.
3. **LLMs are better at writing plugins than raw-Manim scenes.** Every model
   has seen a vast amount of raw Manim. When a domain is missing, ask your
   model to *write the `@element` plugin* — small, focused, testable — rather
   than a whole raw-Manim scene. Then keep authoring in clean EasyManim.

## Testing a plugin

Plugins run under the dry-run adapter like everything else:

```python
def test_orbit_builds():
    from easymanim import Scene

    class Probe(Scene):
        def build(self):
            self.show(self.orbit(), at="center")

    scene = Probe.dry_run()
    scene.build()
    assert scene.plan
```

## Sharing a plugin

Publish a package exposing entry points and it installs like any dependency —
no imports needed in user code:

```toml
# pyproject.toml of easymanim-physics
[project.entry-points."easymanim.elements"]
orbit = "easymanim_physics.elements:orbit_element"

[project.entry-points."easymanim.actions"]
shockwave = "easymanim_physics.actions:shockwave_action"
```

The registry loads entry points on first use (groups `easymanim.elements`,
`easymanim.actions`, `easymanim.themes`, `easymanim.templates`). The path from
"my one-off element" to "community pack" to "PR into core" is the same code
moving between files.
