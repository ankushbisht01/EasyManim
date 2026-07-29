from easymanim import Scene


class FrictionTest(Scene):
    def build(self):
        with self.section("Stagger and Emphasize"):
            eq = self.math("(a + b)^2 = a^2 + 2ab + b^2", parts={"term": "2ab"})
            t1 = self.rich("We can $(a+b)^2$ just write this inline.")
            t2 = self.rich("And another line.")
            t3 = self.rich("Third line.")
            
            g1 = self.group(t1, t2, t3, layout="column")
            self.show(g1)
            self.wait()
            self.hide(g1)
            
            # Use stagger for multiple elements
            self.show(t1, t2, t3, stagger=0.5)
            self.wait()
            
            self.hide(t1, t2, t3)
            self.show(eq)
            self.emphasize(eq.part("term"), color="accent")
            self.wait()
