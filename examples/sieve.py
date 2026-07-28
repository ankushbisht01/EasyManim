from easymanim import Scene, Theme

class SieveOfEratosthenes(Scene):
    def build(self):
        # 1. Setup a title
        title = self.title("Sieve of Eratosthenes")
        self.write(title)
        
        # 2. Add an array of numbers from 2 to 15
        values = list(range(2, 16))
        # Provide indices just for demonstration (though they map to 0..13)
        num_array = self.array(values, indices=False)
        self.show(num_array, below=title, buff="section")
        
        # We need a pointer to track the current prime
        pointer = self.pointer(num_array.part("[0]"), label="p=2", direction=[-1, 1, 0])
        self.show(pointer)
        
        # 3. Simulate Sieve steps
        # First prime is 2. Mark it and cross out multiples.
        with self.beat("Prime 2"):
            self.mark(num_array.part("[0]"), color="success")
        
        with self.beat("Cross out multiples of 2"):
            # Multiples of 2 in this list are 4, 6, 8, 10, 12, 14
            # Values correspond to indices i in [0..13]: index i holds value i+2.
            # So multiples of 2 are at indices: 2, 4, 6, 8, 10, 12
            for i in [2, 4, 6, 8, 10, 12]:
                self.cross_out(num_array.part(f"[{i}]"), color="danger")
                
        # Next prime is 3. Move pointer, mark, and cross out.
        with self.beat("Move to prime 3"):
            new_pointer = self.pointer(num_array.part("[1]"), label="p=3", direction=[-1, 1, 0])
            self.morph(pointer, new_pointer)
            self.mark(num_array.part("[1]"), color="success")
            
        with self.beat("Cross out multiples of 3"):
            # Multiples of 3: 6, 9, 12, 15
            # Indices: 4, 7, 10, 13
            for i in [4, 7, 10, 13]:
                # We can check if it's already crossed out, but crossing it again is visually fine or we just cross the remaining
                if i in [7, 13]: # 9 and 15
                    self.cross_out(num_array.part(f"[{i}]"), color="danger")
                    
        # Conclude
        with self.beat("Remaining are primes"):
            # Remaining indices: 3(5), 5(7), 9(11), 11(13)
            for i in [3, 5, 9, 11]:
                self.mark(num_array.part(f"[{i}]"), color="success")
            self.hide(pointer)
