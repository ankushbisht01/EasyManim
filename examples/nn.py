from easymanim import Scene, Theme

class NeuralNetwork(Scene):
    def build(self):
        # 1. Title
        title = self.title("Feedforward Neural Network")
        self.write(title)
        
        # 2. Create Layers
        # We use the existing 'nodes' primitive to represent neurons in each layer
        input_layer = self.nodes("x1", "x2", "x3", layout="column")
        hidden_layer = self.nodes("h1", "h2", layout="column")
        output_layer = self.nodes("y", layout="column")
        
        # Position and display layers
        self.show(input_layer, at="left", offset=(2.0, -1.0))
        self.show(hidden_layer, beside=input_layer, buff=2.5)
        self.show(output_layer, beside=hidden_layer, buff=2.5)
        
        # 3. Draw Connections (Weights)
        # We use the 'flow' primitive to connect individual node parts!
        with self.beat("Connect input to hidden"):
            for x in ["x1", "x2", "x3"]:
                for h in ["h1", "h2"]:
                    f = self.flow(input_layer.part(x), hidden_layer.part(h))
                    self.show(f, transition="create", run_time=0.15)
                    
        with self.beat("Connect hidden to output"):
            for h in ["h1", "h2"]:
                f = self.flow(hidden_layer.part(h), output_layer.part("y"))
                self.show(f, transition="create", run_time=0.2)
                
        # 4. Forward Pass Animation
        with self.beat("Input activates"):
            # Mark the inputs as active (e.g. data is fed in)
            for x in ["x1", "x2", "x3"]:
                self.mark(input_layer.part(x), color="accent")
                
        with self.beat("Hidden layer processes"):
            # Inputs pass data to hidden layer
            for h in ["h1", "h2"]:
                self.mark(hidden_layer.part(h), color="warning")
            for x in ["x1", "x2", "x3"]:
                self.dim(input_layer.part(x))
                
        with self.beat("Output activates"):
            # Hidden layer passes data to output
            self.mark(output_layer.part("y"), color="success")
            for h in ["h1", "h2"]:
                self.dim(hidden_layer.part(h))
                
        # 5. Conclusion
        with self.beat("Prediction complete"):
            ans = self.text("Prediction = 1.0", color=self.theme.colors.success)
            self.show(ans, below=output_layer, buff="lg")
