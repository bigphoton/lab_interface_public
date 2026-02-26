import math
from numpy import std, array
from time import sleep
import pyvisa 
import os


"""
Script to read the blue-tube temperature sensors.
(Stanford Research Systems Small Instrumentation Module)
"""

class StandardError(Exception):
	def __init__(self, msg):
		self.msg = msg
	def __str__(self):
		return repr(self.msg)


class Tempmeter(object):
	"""
	SC 19/05/2021
	SRS temperature reader object.
	Initialise and read like:
	tm=Tempmeter('ASRL/dev/ttyUSB0::INSTR', instr_port=7)
	tm.measure()
	"""
	read_timeout = 0.5
	unit = 'K'			# {'W', 'mW', 'dBm'}


	def __init__(self, portname=None, instr_port=None,  unit=None):
		#TODO: Use instr_port instead of hard-coding it to 7

		if os.name =='posix':		#If linux, supported

			term_char = '\r\n'
			rm = pyvisa.ResourceManager()
			self.instr_esc_char='zxcv'		#character string required to disconnect from submodule of mainframe
			self.instr_port = instr_port

			self.instr = rm.open_resource(portname, read_termination=term_char)  #open mainframe with pyvisa
			self.instr.write(self.instr_esc_char)								#ensure you are opening mainframe and not submodule
			self.mainframe_ID=self.instr.query("*IDN?")
			print('Connected to mainframe: ' + self.mainframe_ID)

			connection_string="CONN "+ str(self.instr_port) + ", '" + str(self.instr_esc_char) + "'"
			print("Connection string is : " + connection_string)
			self.instr.write(str(connection_string))	#Connect to the submodule of the mainframe
			self.module_ID=self.instr.query('*IDN?')

			#Error catch - if not connecting to module properly
			if self.module_ID==self.mainframe_ID:
				self.instr.write('*RST')							#try reset the mainframe
				self.instr.write(connection_string)	#Connect to the correct port of the mainframe
				self.module_ID=self.instr.query('*IDN?')

				if self.module_ID==self.mainframe_ID:
					raise StandardError('Cannot connect to submodule. Try unplug - replug.')

			print('Connected to module:'+self.module_ID)
			
			if unit is not None:
				self.unit = unit

		else:
			raise Exception('Your grubby Mac has no power here')
				

	def _convert_mag_to_float(self, input_string):
		# This converts the string from the SRS module to a python float

		magnitude = input_string[-4:]
		
		if input_string[0] == "-":
			input_string = input_string[1:]

		coefficient = input_string[0:8]

		# The following is dumb and should be a function and not hard-coded
		# input_string[1] is the decimal point and is skipped
		# the other values are manually placed around the manually placed decimal point
		if magnitude=="E-03":
			value=float("0.00" + coefficient[0] + coefficient[2:])
		elif magnitude=="E-02":
			value=float("0.0" + coefficient[0] + coefficient[2:])
		elif magnitude=="E-01":
			value=float("0." + coefficient[0] + coefficient[2:])
		elif magnitude=="E+00":
			value=float(coefficient)
		elif magnitude=="E+01":
			value=float(coefficient[0]+coefficient[2:3]+"."+coefficient[3:])
		elif magnitude=="E+02":
			value=float(coefficient[0]+coefficient[2:4]+"."+coefficient[4:])
		else:
			value="Error, magnitude not recognised."

		return value


	def measure(self, verbose=False):
	
		[T2K, T4K, T40K, V2K, V4K, V40K] = self.measure_raw()

		T2Kf = self._convert_mag_to_float(T2K)
		T4Kf = self._convert_mag_to_float(T4K)
		T40Kf = self._convert_mag_to_float(T40K)

		V2Kf = self._convert_mag_to_float(V2K)
		V4Kf = self._convert_mag_to_float(V4K)
		V40Kf = self._convert_mag_to_float(V40K)

		if verbose:
			print("T2Kf: ", T4Kf)
			print("V2Kf: ", V4Kf)
			print("T4Kf: ", T4Kf)
			print("V4Kf: ", V4Kf)
			print("T40Kf: ", T40Kf)
			print("V40Kf: ", V40Kf)

		return T2Kf, T4Kf, T40Kf, V2Kf, V4Kf, V40Kf


	def measure_raw(self, verbose=False):
		T2K = self.instr.query("TVAL? 1")
		T4K = self.instr.query("TVAL? 2")
		T40K = self.instr.query("TVAL? 3")

		V2K = self.instr.query("VOLT? 1")
		V4K = self.instr.query("VOLT? 2")
		V40K = 	self.instr.query("VOLT? 3")

		if verbose:
			print("T2K: ", T2K)
			print("V2K: ", V2K)
			print("T4K: ", T4K)
			print("V4K: ", V4K)
			print("T40K: ", T40K)
			print("V40K: ", V40K)

		return T2K, T4K, T40K, V2K, V4K, V40K


	def __del__(self):
		try:
			self.instr.write(self.instr_esc_char)
			self.instr.close()
		except:
			pass


if __name__ == "__main__":
	tm=Tempmeter('ASRL/dev/ttyUSB6::INSTR', instr_port=6)
	readout=tm.measure()
	print("2K stage temp is: ", str(readout[0]), 
	   "\n4K stage temp is: ", str(readout[1]), 
	   "\n40K stage temp is: ", str(readout[2]))
	
	print("4K stage voltage is: ", str(readout[3]), 
	   "\n40K stage voltage is: ", str(readout[4]), 
	   "\n40K stage voltage is: ", str(readout[5]))
	
	print("Raw 2K temperature is: ", str(tm.measure_raw()[0]))


