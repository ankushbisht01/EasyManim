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
