# Design Philosophy

EasyManim is built on five core principles. It is not designed to replace Manim, but rather to complement it by raising the level of abstraction for common animation tasks.

## Principle 1: Intent First, Manim Always Reachable
You should be able to write 80% of a scene by describing *what* should happen, not *how* Manim should draw it. But for the remaining 20%, you should not hit a wall. Every EasyManim `Element` exposes its underlying Manim `Mobject` via `.raw`, and every EasyManim `Scene` exposes the underlying Manim `Scene` via `.manim`.

## Principle 2: Four Concepts Maximum For Daily Use
To keep the cognitive load low, users should only need to understand four concepts to be productive:
1. **Scene**: The container.
2. **Element**: A thing on screen.
3. **Beat**: A moment in time.
4. **Theme**: The visual rules.

## Principle 3: Conventions Are Data, Not Magic
If a `.math()` element parses `r"x^2"` out of an equation, that structure is saved in the Element's `.parts` dictionary. There is no hidden state. Everything is explicit and queryable.

## Principle 4: Convenience Verbs Must Collapse Families, Not Cases
A verb like `self.highlight(target)` is valuable because it abstracts away `VGroup` coloring, text coloring, and stroke vs fill depending on what `target` actually is. It collapses an entire family of boilerplate.

## Principle 5: Compile Early, Render Late
Animation is incredibly slow to render. You should be able to validate your timing, narrative beats, and structural layout in milliseconds before you ever trigger a heavy FFmpeg rendering pass. This is why EasyManim provides `easy check` and `easy plan` commands that run against a dry-run adapter.
