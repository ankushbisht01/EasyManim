from easymanim import Scene

class SimpleScene(Scene):
    def construct(self):
        import easymanim.domains # Ensure domains are loaded
        arr = self.array([1, 2])
        self.show(arr)
        self.wait(0.5)
