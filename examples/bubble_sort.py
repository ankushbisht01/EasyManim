from easymanim import Scene


class BubbleSort(Scene):
    def build(self):
        self.title("Bubble Sort Algorithm")
        
        # 1. State-aware array creation
        arr = self.array([5, 3, 8, 4, 2], name="arr")
        self.show(arr, at="center")
        
        n = len(arr)
        
        # 2. Stateful pointer
        ptr_j = arr.pointer(0, label="j", direction="UP")
        
        for i in range(n):
            for j in range(0, n - i - 1):
                # Update pointer position
                arr.move_pointer(ptr_j, j)
                
                # Compare adjacent elements
                self.caption(f"Comparing {arr.value(j)} and {arr.value(j+1)}")
                arr.compare(j, j + 1)
                
                # Conditional swap
                if arr.value(j) > arr.value(j + 1):
                    self.caption(f"{arr.value(j)} > {arr.value(j+1)}: Swapping")
                    arr.swap(j, j + 1)
                    
                # Reset visual state
                arr.mark(j, color="surface")
                arr.mark(j+1, color="surface")
                
            # The last element in the current pass is sorted
            arr.mark(n - i - 1, color="success")
            self.caption(f"{arr.value(n - i - 1)} is in its sorted position")
            
        self.hide(ptr_j)
        self.caption("Array is fully sorted!")
        self.wait(2)


