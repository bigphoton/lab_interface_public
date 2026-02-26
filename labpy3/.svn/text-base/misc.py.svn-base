"""
Miscellaneous convenience functions for file handling etc.

"""

import os
import datetime as dt


def open_unique_file_w_prefix(prefix = 'File'):

	#write to file
	i = 0
	failed = True
	while failed:
		try:
			fn = dated_folder('{:} {:}.csv'.format(prefix, i))
			file = open(fn, 'x')
			failed = False
		except FileExistsError:
			i += 1
			failed = True
	file.close()
	file = open(fn, 'w')
	return file

def data_folder():
	'''
	returns a path to the Data folder (located on Desktop)
	'''
	split_path = os.path.abspath(__file__).split(os.sep)[:-6]
	split_path[0] += os.sep + "Data" + os.sep
	folder = os.path.join(*split_path)
	return folder

def dated_folder(filename):
	'''
	returns a path with the filename to the Data folder (located on Desktop) and
	puts data in a folder (which is created if it doesn't exist) with todays date.
	'''
	date = dt.datetime.utcnow().strftime("%d-%m-%Y")
	folder = os.path.join(data_folder(), date)
	if not os.path.exists(folder):
		os.mkdir(folder)
	return os.path.join(folder, filename)

# dated_folder("testfile")