import manim as M

from easymanim import Scene


class GeometryAPI(Scene):
    def build(self):
        with self.section("Geometry Verbs and Returns"):
            # Geometry components accepting theme colors directly
            r1 = self.rect(2, 2, fill="accent")
            c1 = self.circle(1.5, fill="success", stroke="muted")
            
            # show returns elements
            c_ret = self.show(c1, at="left")
            r_ret = self.show(r1, beside=c1)
            self.wait(0.5)
            
            # math with colors
            eq = self.math(
                "(a + b)^2 = a^2 + 2ab + b^2", 
                colors={"a^2": "accent", "b^2": "warning", "2ab": "success"}
            )
            self.show(eq, below=c1)
            self.wait(0.5)
            
            # emphasize parts that were automatically isolated by color
            self.emphasize(eq.part("2ab"))
            self.wait(0.5)
            
            self.hide(c1, r1, eq)
            
        with self.section("Raw Mobjects and Variadic Targets"):
            # Raw Mobjects
            m1 = M.Star(color="#ff0000").scale(0.5).shift(M.LEFT * 2)
            m2 = M.RegularPolygon(n=6, color="#00ff00").scale(0.5).shift(M.RIGHT * 2)
            
            # Animation verbs accept raw Mobjects and multiple targets natively
            self.show(m1, m2)
            self.emphasize(m1, m2, color="accent")
            self.wait(0.5)
            
            # auto cleanup testing: raw objects should disappear on exit because of auto-ID wrapper
