import os
import csv

file_name = 'NewSampleFile.csv'

with open(file_name,'w+') as f:
	writer = csv.writer(f)
	writer.writerow(['BigFoo','BigBar', 'BigCross'])
os.chmod(file_name, 0o644)

print('All Done!')