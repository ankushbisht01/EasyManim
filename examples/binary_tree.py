from easymanim import Scene


class BinaryTree(Scene):
    def build(self):
        self.title("Binary Search Tree")
        
        edges = [
            (8, 3), (8, 10),
            (3, 1), (3, 6),
            (6, 4), (6, 7),
            (10, 14), (14, 13)
        ]
        
        tree = self.tree(edges=edges, name="bst")
        self.show(tree, duration=2.0)
        
        self.wait(0.5)
        self.title("Searching for 7")
        
        # We can highlight the path
        path = [8, 3, 6, 7]
        for node in path:
            self.mark(tree.part(f"node_{node}"), color="accent", duration=0.8)
            self.wait(0.2)
            
        self.mark(tree.part("node_7"), color="success", duration=1.0)
        self.title("Found 7!")
        
        self.wait(2)


