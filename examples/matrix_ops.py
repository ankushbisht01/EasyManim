from easymanim import Scene


class MatrixOps(Scene):
    def build(self):
        with self.section("Universal Operations on Matrices"):
            self.title("GridElement Operations")
            
            # Create a 3x3 matrix
            mat = self.matrix([
                [1, 2, 3],
                [4, 5, 6],
                [7, 8, 9]
            ])
            self.show(mat)
            self.wait()
            
            # Use mark
            with self.beat("Mark an element"):
                self.caption("We can mark a cell by its (r, c) tuple index.")
                mat.mark((1, 1), color="success")
            
            # Use set
            with self.beat("Set an element"):
                self.caption("We can update its value in-place.")
                mat.set((1, 1), 99)
                
            # Use compare
            with self.beat("Compare two elements"):
                self.caption("We can compare two cells.")
                mat.compare((0, 0), (2, 2))
                
            # Use swap
            with self.beat("Swap two elements"):
                self.caption("And we can swap them visually and logically!")
                mat.swap((0, 0), (2, 2))
                
            # Use pointer
            with self.beat("Point to an element"):
                self.caption("Pointers work on any stateful structure.")
                ptr = mat.pointer((0, 2), label="target", direction=[1, 0, 0])
                
            with self.beat("Move pointer"):
                self.caption("And can be moved easily.")
                mat.move_pointer(ptr, (2, 0))
                
            self.wait("read")
