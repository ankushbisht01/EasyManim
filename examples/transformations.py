"""
Tests for high level abstractions.
"""
from easymanim import Scene


class Transformations(Scene):
    def build(self):
        with self.beat("Create plane"):
            plane = self.vector_plane()
            self.show(plane)
            
        with self.beat("Apply linear transformation"):
            # Shear matrix
            self.apply_matrix(plane, [[1, 1], [0, 1]])
            
        with self.beat("Apply non linear transformation"):
            self.apply_function(plane, lambda p: [p[0] + 0.1 * p[1]**2, p[1], p[2]])
            
        with self.beat("Create graph"):
            graph = self.tree([("A", "B"), ("B", "C"), ("C", "D")])
            self.show(graph)
            
        with self.beat("Highlight path"):
            self.highlight_path(graph, ["A", "B", "C", "D"])
            
        with self.beat("Create array and rearrange"):
            arr = self.array([10, 20, 30])
            self.show(arr)
            self.rearrange(arr, [2, 0, 1])
