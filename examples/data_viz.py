from easymanim import Scene, Theme


class DataViz(Scene):
    def build(self):
        title = self.title("Data Visualization: Bar Chart & Themes")
        self.write(title)
        
        # We start with the default (Dark) theme
        data_values = [15, 22, 10, 30, 25]
        labels = ["A", "B", "C", "D", "E"]
        
        with self.beat("Draw Bar Chart"):
            chart = self.bar_chart(data_values, bar_names=labels)
            self.show(chart, below=title, buff="lg")
            
        with self.beat("Highlight max value"):
            self.mark(chart.part("D"), color="success")
            
        with self.beat("Dim min value"):
            self.dim(chart.part("C"))
            
        # Switch to Dracula Theme!
        with self.theme_scope(Theme.dracula()):
            dracula_title = self.title("Switched to Dracula Theme")
            with self.beat("Dracula Theme Application"):
                self.morph(title, dracula_title)
                # Re-render chart under new theme
                new_chart = self.bar_chart(data_values, bar_names=labels)
                if hasattr(new_chart.raw, "move_to"):
                    new_chart.raw.move_to(chart.raw.get_center())
                self.morph(chart, new_chart, match="replace")
                chart = new_chart
                
            with self.beat("Create Table"):
                # Show the corresponding data in a table
                table_data = [
                    ["Category", "A", "B", "C", "D", "E"],
                    ["Value", 15, 22, 10, 30, 25]
                ]
                table = self.table(table_data)
                self.show(table, below=chart, buff="md")
                
        # Switch to Monokai Theme!
        with self.theme_scope(Theme.monokai()):
            monokai_title = self.title("Switched to Monokai Theme")
            with self.beat("Monokai Theme Application"):
                self.morph(dracula_title, monokai_title)
                
                # Re-render chart and table
                new_chart2 = self.bar_chart(data_values, bar_names=labels)
                if hasattr(new_chart2.raw, "move_to"):
                    new_chart2.raw.move_to(chart.raw.get_center())
                self.morph(chart, new_chart2, match="replace")
                
                new_table = self.table(table_data)
                if hasattr(new_table.raw, "move_to"):
                    new_table.raw.move_to(table.raw.get_center())
                self.morph(table, new_table, match="replace")
