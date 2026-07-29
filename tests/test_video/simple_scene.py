from easymanim import Scene


class SimpleScene(Scene):
    def construct(self):
        arr = self.array([1, 2])
        self.show(arr)
        self.wait(0.5)
