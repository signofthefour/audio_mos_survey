import json
import os
import math
import scipy.stats as stats  # For t-distribution critical value
from collections import defaultdict
from rich.console import Console
from rich.table import Table

# Initialize dictionaries to store sums, counts, and individual scores for each method
scores_sum = defaultdict(float)
scores_count = defaultdict(int)
scores_list = defaultdict(list)  # To store individual scores for std calculation

# Directory containing JSON files
results_dir = "./results"

# Iterate through all files in the results directory
for filename in os.listdir(results_dir):
    if filename.endswith(".json"):
        file_path = os.path.join(results_dir, filename)
        try:
            with open(file_path, 'r') as f:
                data = json.load(f)
                
                # Process each sample in the JSON file
                for sample_id, scores in data.items():
                    for method, score in scores.items():
                        scores_sum[method] += score
                        scores_count[method] += 1
                        scores_list[method].append(score)  # Store individual score
        except Exception as e:
            print(f"Error processing {filename}: {e}")

# Function to calculate standard deviation
def calculate_std(scores, mean, count):
    if count <= 1:
        return 0.0
    variance = sum((x - mean) ** 2 for x in scores) / (count - 1)  # Sample variance
    return math.sqrt(variance)

# Create a rich table for visualization
console = Console()
table = Table(title="Average MOS Scores", show_header=True, header_style="bold magenta")
table.add_column("Method", style="cyan", justify="left")
table.add_column("Average Score", style="green", justify="right")
table.add_column("Std Error", style="blue", justify="right")
table.add_column("95% CI (±)", style="purple", justify="right")  # New column for confidence interval
table.add_column("Sample Count", style="yellow", justify="right")

# Compute and add averages, standard errors, and confidence intervals to the table
for method in sorted(scores_sum.keys()):
    count = scores_count[method]
    avg = scores_sum[method] / count if count > 0 else 0
    std = calculate_std(scores_list[method], avg, count)
    std_error = std / math.sqrt(count) if count > 0 else 0  # Standard error of the mean
    
    # Calculate 95% confidence interval (± value)
    if count > 1:
        # Use t-distribution critical value for 95% CI (two-tailed, df = count - 1)
        critical_value = stats.t.ppf(0.975, df=count-1)  # 0.975 for 95% CI (two-tailed)
        ci_range = critical_value * std_error
    else:
        ci_range = 0.0  # No CI for single sample or no data
    
    table.add_row(method, f"{avg:.2f}", f"{std_error:.2f}", f"±{ci_range:.2f}", str(count))

# Display the table
console.print(table)