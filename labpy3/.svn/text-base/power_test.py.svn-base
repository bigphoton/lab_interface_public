import math
from numpy import std, array
from time import sleep
import pyvisa

class StandardError(Exception):
	def __init__(self, msg):
		self.msg = msg
	def __str__(self):
			return repr(self.msg)

class Powermeter(object):
	
	"""
	Thorlabs powermeter object.
	Initialise and read like:
	  pm = powermeter.Powermeter('PM100USB', 'P2005655', unit = 'W', wavelength = 2050.0, averages = 2000)
	  pm.measure()
	"""
	
	read_timeout = 0.1
	unit = 'W'			# {'W', 'mW', 'dBm'}
	model = None		# This is populated with the powermeter model, for handling different interfaces. Case sensitive
						# Supported models: N7747A; PM100D; PM100USB
						# 		for r in resources:

	def __init__(self, model=None, serial=None, unit=None, wavelength=None, averages=None):

		rm = pyvisa.ResourceManager()
		resources = rm.list_resources()
		
		self.serial = serial
		pm_serial = None
		instrs = []
		
		for r in resources:
			if serial in r.split('::'):
				pm_serial = r
				instr = rm.open_resource(pm_serial)
				print('Resource is {:}'.format(pm_serial))
			else:
				print('Serial is not associated with {:}'.format(r))
				continue
		
		instr.timeout = 2
		instr.close()

		self.instr = rm.open_resource(pm_serial)
		print(self.instr)
		
		# Set up default and initialisation values
		if wavelength is not None:
			self.set_wavelength(wavelength)
		if averages is not None:
			self.set_averages(averages)
		if unit is not None:
			self.unit = unit
		
	def measure(self, channel = 1):
			r = float(self.instr.query('READ?'))
			result_W = float(self.instr.query('read?;*OPC?', delay=self.read_timeout).split(";")[0])

			if math.isnan(result_W):
				result_W = 0.
			if self.unit == 'W':
				return result_W
			elif self.unit == 'mW':
				return result_W * 1000
			elif self.unit == 'dBm':
				return (10 * math.log( result_W * 1000, 10) ) if result_W > 0 else float('nan')
			else:
				raise AttributeError('Measurement unit, {0}, unrecognised.'.format(self.unit)) 
		
if __name__ == "__main__":
	pm = Powermeter(model='PM100D', serial='P0011491')
	measure = pm.measure()
	print(measure)