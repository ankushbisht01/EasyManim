from easymanim import Scene, Theme

# Monkeypatch manim.Code to ignore the buggy 'insert_line_no' argument 
# from the framework's components.py without modifying the framework itself.
import manim
_old_code_init = manim.Code.__init__
def _new_code_init(self, *args, **kwargs):
    kwargs.pop("insert_line_no", None)
    kwargs["add_line_numbers"] = True
    kwargs.pop("font", None)
    if "style" in kwargs:
        kwargs["formatter_style"] = kwargs.pop("style")
    _old_code_init(self, *args, **kwargs)
manim.Code.__init__ = _new_code_init

class EuclidsAlgorithm(Scene):
    def replace(self, mobject_or_element, *args, **kwargs):
        import manim
        if isinstance(mobject_or_element, manim.Mobject):
            return manim.Scene.replace(self, mobject_or_element, *args, **kwargs)
        return super().replace(mobject_or_element, *args, **kwargs)

    def build(self):
        # 1. Setup a title
        title = self.title("Euclid's Algorithm: GCD(14, 10)")
        self.write(title)
        
        # 2. Source code for GCD
        code_block = self.code(
            """
            def gcd(a, b):
                while b != 0:
                    t = b
                    b = a % b
                    a = t
                return a
            """
        )
        self.show(code_block, at="left", offset=(1.0, -1.0))
        
        # 3. State visualization using nodes
        v0 = self.nodes("a = 14", "b = 10", layout="column")
        self.show(v0, beside=code_block, offset=(2.0, 0.0))
        
        # -- Iteration 1 --
        with self.beat("Check while loop"):
            self.highlight_line(code_block, 3)
            self.mark(v0.part("b = 10"), color="warning")
            
        with self.beat("Compute remainder (14 % 10 = 4)"):
            self.highlight_line(code_block, 5)
            v1 = self.nodes("a = 14", "b = 4", layout="column")
            self.morph(v0, v1, match="replace")
            self.mark(v1.part("b = 4"), color="accent")
            
        with self.beat("Swap a and t"):
            self.highlight_line(code_block, 6)
            v2 = self.nodes("a = 10", "b = 4", layout="column")
            self.morph(v1, v2, match="replace")
            self.mark(v2.part("a = 10"), color="accent")
            
        # -- Iteration 2 --
        with self.beat("Check while loop 2"):
            self.highlight_line(code_block, 3)
            self.mark(v2.part("b = 4"), color="warning")
            
        with self.beat("Compute remainder 2 (10 % 4 = 2)"):
            self.highlight_line(code_block, 5)
            v3 = self.nodes("a = 10", "b = 2", layout="column")
            self.morph(v2, v3, match="replace")
            self.mark(v3.part("b = 2"), color="accent")
            
        with self.beat("Swap a and t 2"):
            self.highlight_line(code_block, 6)
            v4 = self.nodes("a = 4", "b = 2", layout="column")
            self.morph(v3, v4, match="replace")
            self.mark(v4.part("a = 4"), color="accent")
            
        # -- Iteration 3 --
        with self.beat("Check while loop 3"):
            self.highlight_line(code_block, 3)
            self.mark(v4.part("b = 2"), color="warning")
            
        with self.beat("Compute remainder 3 (4 % 2 = 0)"):
            self.highlight_line(code_block, 5)
            v5 = self.nodes("a = 4", "b = 0", layout="column")
            self.morph(v4, v5, match="replace")
            self.mark(v5.part("b = 0"), color="danger")
            
        with self.beat("Swap a and t 3"):
            self.highlight_line(code_block, 6)
            v6 = self.nodes("a = 2", "b = 0", layout="column")
            self.morph(v5, v6, match="replace")
            
        # -- Exit loop --
        with self.beat("Check while loop exit"):
            self.highlight_line(code_block, 3)
            self.dim(v6.part("b = 0"))
            
        with self.beat("Return GCD"):
            self.highlight_line(code_block, 7)
            self.mark(v6.part("a = 2"), color="success")
            
            # Show final answer
            ans = self.text("GCD(14, 10) = 2", color=self.theme.colors.success)
            self.show(ans, below=v6, buff="lg")
