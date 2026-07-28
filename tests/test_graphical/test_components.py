from manim import *
from manim.utils.testing.frames_comparison import frames_comparison
from easymanim import Scene

__module_test__ = "components"

@frames_comparison(last_frame=True)
def test_array_element(scene):
    # To test easymanim components using Manim's testing framework,
    # we instantiate easymanim's Scene, and wrap the operations.
    
    # Actually, easymanim.Scene manages its own `scene.manim`. 
    # But `frames_comparison` provides a raw manim scene as the argument.
    # We can inject this manim scene into our easymanim scene for testing,
    # or just use easymanim.components directly inside the manim scene.
    
    # easymanim.Scene handles setting up the Manim backend, but here we can just invoke the registry directly.
    import easymanim.domains # Ensure domains are loaded
    from easymanim.registry import registry
    
    class MockScene(Scene):
        @property
        def manim(self):
            return scene
            
    es_scene = MockScene()
    
    array_factory = registry.resolve("elements", "array")
    arr = array_factory(es_scene, [1, 2, 3])
    
    scene.add(arr.raw)

@frames_comparison(last_frame=True)
def test_code_element(scene):
    import easymanim.domains
    from easymanim.registry import registry
    class MockScene(Scene):
        @property
        def manim(self): return scene
    es_scene = MockScene()
    
    code_factory = registry.resolve("elements", "code")
    code = code_factory(es_scene, "def hello():\n    print('world')")
    scene.add(code.raw)

@frames_comparison(last_frame=True)
def test_sieve_element(scene):
    # Testing some mark behavior from Sieve or general node/array behavior
    import easymanim.domains
    from easymanim.registry import registry
    class MockScene(Scene):
        @property
        def manim(self): return scene
    es_scene = MockScene()
    
    array_factory = registry.resolve("elements", "array")
    arr = array_factory(es_scene, [2, 3, 4, 5])
    # manually set surface color
    surface = arr.part("[0]").parts["surface"]
    surface.set_fill(color="#34D399", opacity=1)
    
    scene.add(arr.raw)
