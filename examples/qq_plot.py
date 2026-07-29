from easymanim import Scene


class QQPlotExplainer(Scene):
    def build(self):
        # 1. Introduction (10s)
        self.caption("How do we know if our real-world data is truly Normal?")
        
        with self.beat("Show Normal Distribution"):
            norm = self.normal_distribution(mu=0, sigma=1)
            # Position the normal distribution slightly up
            self.show(norm, at="top", offset=(0, -1))
            self.wait("read")
            
        with self.beat("Hide Normal Distribution"):
            self.hide(norm)
            
        # 2. The 1D Data (10s)
        self.caption("A QQ Plot sorts our data and compares it to a theoretical ideal.")
        
        # We will use 9 dots representing standard normal quantiles
        # Approx quantiles for 10%, 20%, ..., 90%
        # -1.28, -0.84, -0.52, -0.25, 0, 0.25, 0.52, 0.84, 1.28
        theoretical_x = [-1.28, -0.84, -0.52, -0.25, 0, 0.25, 0.52, 0.84, 1.28]
        sample_y_normal = theoretical_x.copy() # perfectly normal data
        
        with self.beat("Spawn 1D Data"):
            number_line = self.line(start=(-4, -1, 0), end=(4, -1, 0), color="muted")
            self.show(number_line)
            
            # Spawn dots along the 1D line (using theoretical_x roughly mapped to physical space)
            # We'll just place them evenly spaced in 1D first, or based on their actual value.
            # Let's map their value to x directly.
            dots = []
            for val in sample_y_normal:
                d = self.dot(at=(val * 2, -1), color="accent", radius=0.15)
                dots.append(d)
                
            # Stagger spawn dots
            for d in dots:
                self.show(d, run_time=0.2)
            
            self.wait("read")
            
        # 3. The 2D QQ Plot (20s)
        self.caption("We plot Theoretical Normal Quantiles (X) against our Sample Quantiles (Y).")
        
        with self.beat("Morph to 2D Plane"):
            self.hide(number_line)
            
            # Plane with axes
            plane = self.vector_plane(x_range=(-3, 3, 1), y_range=(-3, 3, 1))
            self.show(plane)
            
            # Theoretical labels? The plane has them built-in if we configured it, but it's okay.
            # Draw diagonal y=x line
            diag = self.line(start=(-3, -3, 0), end=(3, 3, 0), color="muted")
            self.show(diag)
            
            self.wait("read")
            
        self.caption("If the dots hug this straight line, your data is Normally distributed!")
        
        with self.beat("Move dots to 2D coordinates"):
            # Move dots to (x, y) = (theoretical, sample)
            # In our vector plane, 1 unit = 1 physical unit (usually)
            # We slide each dot to (theoretical_x, sample_y_normal)
            for i, d in enumerate(dots):
                x = theoretical_x[i]
                y = sample_y_normal[i]
                self.slide(d, to=(x, y))
                
            self.wait("read")
            
        # 4. Deviations and Heavy Tails (20s)
        self.caption("But if the points curve away at the ends...")
        
        with self.beat("Heavy Tails Animation"):
            # Sample data (heavy tails): -2.5, -1.2, -0.6, -0.2, 0, 0.2, 0.6, 1.2, 2.5.
            heavy_tails_y = [-2.5, -1.2, -0.6, -0.2, 0, 0.2, 0.6, 1.2, 2.5]
            
            for i, d in enumerate(dots):
                x = theoretical_x[i]
                y = heavy_tails_y[i]
                # Morph to heavy tails!
                self.slide(d, to=(x, y), run_time=1.5, easing="ease_in_out_cubic")
                
            self.wait("read")
            
        self.caption("...it means your data has 'heavy tails' and extreme outliers.")
        
        with self.beat("Highlight Tails"):
            # Highlight extreme dots
            self.emphasize(dots[0], dots[1], color="danger")
            self.emphasize(dots[-1], dots[-2], color="danger")
            self.wait("read")
            
        self.caption("A QQ plot instantly reveals the true shape of your data.")
        
        with self.beat("Fade Out"):
            self.wait("read")
