import manim as m

from easymanim import Scene, Theme


class DomainExample(Scene):
    def build(self) -> None:
        # Title
        title = self.title("EasyManim Domains (ADA, LinAlg, Prob)")
        self.show(title)
        
        # 1. ADA (Tree)
        self.cross_out(title, run_time=0.5)
        ada_title = self.title("1. Analysis & Design of Algorithms")
        self.show(ada_title)
        
        tree = self.tree([("A", "B"), ("A", "C"), ("B", "D"), ("B", "E")])
        if hasattr(tree.raw, "scale"):
            tree.raw.scale(1.5).shift(m.DOWN * 1)
        self.show(tree)
        
        self.wait(1)
        self.hide(ada_title, tree)
        
        # 2. Linear Algebra (Matrix & Vector)
        linalg_title = self.title("2. Linear Algebra")
        self.show(linalg_title)
        
        matrix = self.matrix([[1, 2], [3, 4]])
        if hasattr(matrix.raw, "shift"):
            matrix.raw.shift(m.LEFT * 2 + m.DOWN * 1)
            
        vector = self.vector([2, 1, 0], label="v")
        if hasattr(vector.raw, "shift"):
            vector.raw.shift(m.RIGHT * 2 + m.DOWN * 1)
        
        self.show(matrix, vector)
        self.wait(1)
        
        self.hide(linalg_title, matrix, vector)
        
        # 3. Probability (Venn & Normal Dist)
        prob_title = self.title("3. Probability & Statistics")
        self.show(prob_title)
        
        with self.theme_scope(Theme.dracula()):
            venn = self.venn_diagram("A", "B", "C")
            if hasattr(venn.raw, "scale"):
                venn.raw.scale(0.8).shift(m.LEFT * 3 + m.DOWN * 1)
                
            normal = self.normal_distribution(0, 1)
            if hasattr(normal.raw, "scale"):
                normal.raw.scale(0.8).shift(m.RIGHT * 3 + m.DOWN * 1)
                
            self.show(venn, normal)
            self.wait(1)
