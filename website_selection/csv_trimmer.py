import csv
import sys

input_file = sys.argv[1]

with open(input_file,"r") as domains_file:
    output_file = input_file[:-3] + "txt"
    reader = csv.reader(domains_file)
    next(reader)
    
    with open(output_file,"w") as output:
        for row in reader:
            output.write(row[2] + "\n")

