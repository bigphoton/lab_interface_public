from datetime import datetime
import serial
import sys
import re
from numpy import arange, zeros
import math
from time import sleep
import pandas as pd

from labpy3.powermeter import Powermeter
from labpy3 import osa
#from powermeter import Powermeter

# Set default port (COM6 for windows locally with USB converter)
if sys.platform.startswith('win'):
	DEFAULT_PORT = 'COM6'
else:
	DEFAULT_PORT = '/dev/ttyUSB0'


class PiezoController(serial.Serial):
	'''
	Python class for controlling voltages to 3-axis ThorLabs MDT693A
	'''

	
	# Note 75V is the maximum voltage the Nanomax can handle!
	def __init__(self, MAX_VOLTAGE = 75.0, port=DEFAULT_PORT, baudrate=115200):
		
		self.MAX_VOLTAGE = MAX_VOLTAGE
		
		# Initialise the class using super class of (py)serial
		serial.Serial.__init__(self, port, baudrate, timeout=0.1)
		
#         # Initialise the class x,y,z axes
#         for axis in ['x', 'y', 'z']:
#             self.get_voltage(axis)
		
		# Close any open connections and open a serial connection
		self.close()
		self.open()
	
	def cmd(self, command, verbose = False):
		'''
		Send a command to the MDT693A
		'''
		self.write( (str(command)+'\r').encode('utf-8'))
		# Have a timeout so that writing successive strings does not interrupt
		# the last command
		if verbose:
			print ('did command:', str(command) + '\r')
		sleep(0.03)
	
	def response(self):
		'''
		Get response and convert to a float if there's a match
		'''
		resp = self.read()
		if resp == b'':
			return
		
	# Loop until we hit the end line character
		while resp[-1] != '\r':
			r = self.read()
			resp = resp + r
			if r == b'':
				break
		
		# Search the response to extract the number
		match = re.search('\[(.*)\]', str(resp))
		if match:
			# If the match has square brackets then we convert this to a float
			result = float(match.group(1))
			return result
		else:
			return
	
	def get_voltage(self, axis):
		'''
		get the voltage for the x,y,z axes
		--------
		axis - (str) x y or z axis to set the voltage        
		'''
		if axis not in ["x", "y", "z"]:
			self.close_connection()
			raise RuntimeError("%s axis is not in (x,y,z)" % axis)
		self.cmd("{}r?".format(axis))
		voltage = self.response()
		return voltage
	
	def set_voltage(self, axis, voltage, step=2.5):
		'''
		set the voltage on the piezo controller
		#=======================================================================
	 home/ds17377/anaconda3/bin/python   # PLEASE USE Z-AXIS WITH CAUTION WHEN THE VGA IS NEAR THE SURFACE OF THE
		# CHIP
		#=======================================================================
		---------
		axis - (str) x y or z axis to set the voltage
		voltage - (float) voltage to set on the piezo controller
		'''
		if axis not in ["x", "y", "z"]:
			self.close_connection()
			raise RuntimeError("%s axis is not in (x,y,z)" % axis)
		if not 0.0 <= voltage <= self.MAX_VOLTAGE:
			self.close_connection()
			raise RuntimeError("The current voltage (%s V) must be between 0V and %s V" % (voltage, self.MAX_VOLTAGE))
		if step > 5.0:
			raise TypeError('Step size %s V must be less than %s V'%(voltage, step))
		
		# Break down into smaller steps if the change is too large
		current_voltage = self.get_voltage(axis)

		if abs(current_voltage - voltage) > step:
			if (current_voltage - voltage) < 0:
				intermediate = arange(current_voltage, voltage, step)
			else:
				intermediate = arange(voltage, current_voltage, step)[::-1]
			
			for i in intermediate:
				self.cmd("{}v0{}".format(axis, i))
#                 sleep(0.03)
			
		
		# This is the string that we send over serial to MDT693A
		self.cmd("{}v0{}".format(axis, voltage))
#         setattr(self, axis, voltage)
	
	
	def jog(self, axis, voltage_increment):
		'''
		Increment/decrement the voltages on a given axis by a voltage
		--------
		axis - (str) x y or z axis to set the voltage
		voltage - (float) voltage to set on the piezo controller
		'''
		if axis not in ["x", "y", "z"]:
			self.close_connection()
			raise RuntimeError("%s axis is not in (x,y,z)" % axis)
		
		v = pc.get_voltage(axis)
		new_voltage = v + voltage_increment
		
		if not 0.0 <= new_voltage <= self.MAX_VOLTAGE:
			self.close_connection()
			raise RuntimeError("The current voltage (%s V) must be between 0V and %s V" % (new_voltage, self.MAX_VOLTAGE))
		
		self.set_voltage(axis, new_voltage)
	
	
	def set_voltage_rel(self, axis, r):
		'''
		set relative voltage on the piezo controller (i.e. between 0 and
		MAX_VOLTAGE.
		#=======================================================================
		# PLEASE USE Z-AXIS WITH CAUTION WHEN THE VGA IS NEAR THE SURFACE OF THE
		# CHIP
		#=======================================================================
		-------
		axis - (str) x y or z axis to set the voltage
		voltage - (float) number between 0 and 1 for piezo controller where
				0 is zero voltage and 1 is MAX_VOLTAGE
		'''
		if axis not in ["x", "y", "z"]:
			self.close_connection()
			raise RuntimeError("%s axis is not in (x,y,z)" % axis)
		if not 0.0 <= r <= 1.0:
			self.close_connection()
			raise RuntimeError("The relative voltage must be between 0 and 1")
		self.set_voltage(axis, r*self.MAX_VOLTAGE)
#         setattr(self, axis, r*self.MAX_VOLTAGE)
	
	def half_xy_axes(self):
		'''
		set the voltages on the x, y piezos to half of the max voltage
		'''
		self.set_voltage_rel('x', 0.5)
		self.set_voltage_rel('y', 0.5)
		
	def zero_all_axes(self):
		'''
		Set all the axis to zero
		#############################################################
		WARNING DO NOT EXECUTE THIS COMMAND WHEN VGA IS NEAR THE CHIP
		#############################################################
		'''
		self.set_voltage("x", 0.0)
		self.set_voltage("y", 0.0)
		self.set_voltage("z", 0.0)

	#=======================================================================
	# Simple recoupling algorithms added by DAS 14/12/21
	#=======================================================================

	def scan1Daxis(self, axis, pm, del_v, v_step):

		v0 = self.get_voltage(axis = axis)
		dwell_t = 0.1

		v_min = v0 - del_v/2.
		v_max = v0 + del_v/2.
		vs = arange(v_min, v_max + v_step, v_step)
		v_optimal = v0

		print(vs)

		power = 0 
		maxpower = 0

		for v in vs:

			v_0 = v
			self.set_voltage(axis=axis, voltage = v_0)
			sleep(dwell_t)

			power = pm.measure()

			if power > maxpower:
				maxpower = power
				v_optimal = v_0

		self.set_voltage(axis = axis, voltage = v_optimal)

		return v_optimal

	def bound_voltage(self,voltages_in, v_min=1, v_max=74):
		for index in range(len(voltages_in)):
			voltage = voltages_in[index]  # Retrieve the voltage at the current index
			if (voltage < v_min):
				voltage = v_min
			if (voltage > v_max):
				voltage = v_max
			voltages_in[index] = voltage  # Update the voltage in the list
		return voltages_in

	def mw_to_dbm(self, mw):
		if mw <= 0:
			return -45
		else:
			return 10 * math.log10(mw)

	def scan2Daxis(self, axis_0, axis_1, pm_1, pm_tap, del_v, v_step, wavelength, pm_1_is_OSA=False, OSA_settings=None, verbose=True, store_values=False, mW=False):
		stored_values = []
		v0_0 = self.get_voltage(axis = axis_0)
		v0_1 = self.get_voltage(axis = axis_1)
		dwell_t = 0.1

		# Axis 0 settings
		v_min_0 = v0_0 - del_v/2.
		v_max_0 = v0_0 + del_v/2.

		# Ensure voltages are within bounds
		if v_min_0 < 0 or v_max_0 > self.MAX_VOLTAGE:
			print(f"Warning: {axis_0} axis voltages out of bounds, adjusting to fit within 0-{self.MAX_VOLTAGE} V")
			v_min_0 = max(0, v_min_0)
			v_max_0 = min(self.MAX_VOLTAGE, v_max_0)

		v_sweep_0 = arange(v_min_0, v_max_0 + v_step, v_step)
		self.bound_voltage(voltages_in=v_sweep_0)
		print(f"axis_0 voltages {v_sweep_0}")

		# Axis 1 settings
		v_min_1 = v0_1 - del_v/2.
		v_max_1 = v0_1 + del_v/2.

		# Ensure voltages are within bounds
		if v_min_1 < 0 or v_max_1 > self.MAX_VOLTAGE:
			print(f"Warning: {axis_1} axis voltages out of bounds, adjusting to fit within 0-{self.MAX_VOLTAGE} V")
			v_min_1 = max(0, v_min_1)
			v_max_1 = min(self.MAX_VOLTAGE, v_max_1)

		v_sweep_1 = arange(v_min_1, v_max_1 + v_step, v_step)
		self.bound_voltage(voltages_in=v_sweep_1)
		print(f"axis_1 voltages {v_sweep_1}")

		v_optimal_0 = v0_0  # Set to initial voltages
		v_optimal_1 = v0_1

		power = 0 
		maxpower = 0

		# Set wavelength of the powermeters (if not OSA)
		if pm_1_is_OSA is False:
			pm_1.set_wavelength(wavelength)
		pm_tap.set_wavelength(wavelength)

		for i, vs_0 in enumerate(v_sweep_0):

			v_0 = vs_0
			self.set_voltage(axis=axis_0, voltage = v_0)
			sleep(dwell_t)

			for j, vs_1 in enumerate(v_sweep_1):

				v_1 = vs_1
				self.set_voltage(axis=axis_1, voltage = v_1)
				sleep(dwell_t)
				
				if(mW):
					if pm_1_is_OSA:
						raise RuntimeError("Cannot have OSA as pm_1 when using mW option")
					p1 = self.mw_to_dbm(pm_1.measure())
					p2 = self.mw_to_dbm(pm_tap.measure())
					power = p1 - p2
				else:
					if pm_1_is_OSA:
						power = pm_1.get_osa_power(wavelength, OSA_settings) - pm_tap.measure()
					else:
						power = pm_1.measure() - pm_tap.measure()

				if (i==0 and j==0):
					maxpower = power
					v_optimal_0 = v_0
					v_optimal_1 = v_1

				if (verbose):
					print(f'Power {power} with max {maxpower}')

				if store_values:
					stored_values.append({'x': v_0, 'y': v_1, 'power': power})

				if power > maxpower:
					if (verbose):
						print('New Max Found')
					maxpower = power
					v_optimal_0 = v_0
					v_optimal_1 = v_1

		self.set_voltage(axis = axis_0, voltage = v_optimal_0)
		self.set_voltage(axis = axis_1, voltage = v_optimal_1)

		return v_optimal_0, v_optimal_1, stored_values
	

	

	
	def close_connection(self):
		self.close()
	
	def __del__(self):
		self.close()
	
	
	'''
	Convenience methods for setting voltages. Example usage:
		>>> piezo.x = 10
		>>> print (piezo.y)
	'''
	
	@property
	def x(self):
		return self.get_voltage('x')
	
	@x.setter
	def x(self, v):
		self.set_voltage('x', v)
	
	@property
	def y(self):
		return self.get_voltage('y')
	
	@y.setter
	def y(self, v):
		self.set_voltage('y', v)

	@property
	def z(self):
		return self.get_voltage('z')
	
	@z.setter
	def z(self, v):
		self.set_voltage('z', v)
		
	@property
	def voltages(self):
		return (self.x, self.y, self.z)
	

if __name__ == "__main__":

	' Optimize for 60 mins'
	"""n = 6
	int = 10*60 #seconds
	powers = []
	ts = []
	t = 0

	pm = Powermeter(serial = 'P0028719', model = 'PM100D', wavelength= 2050, unit='mW', averages= 1000)
	
	pc1 = PiezoController(port='/dev/ttyUSB7')
	pc2 = PiezoController(port='/dev/ttyUSB6')

	for i in range(n):

		ts.append(t)

		pc1.scan2Daxis(axis_0 = 'y', axis_1 = 'z', pm = pm, del_v = 4.0, v_step = 1)
		pc1.scan1Daxis(axis = 'x', pm = pm, del_v = 4, v_step = 1)

		pc2.scan2Daxis(axis_0 = 'y', axis_1 = 'z', pm = pm, del_v = 4.0, v_step = 1)
		pc2.scan1Daxis(axis = 'x', pm = pm, del_v = 4, v_step = 1)
		
		pm_out = pm.measure()
		powers.append(pm_out)

		sleep(int)
		t += int

	pc1.close_connection()
	pc2.close_connection()

	data = {'Time Elapsed (s)':ts, 'Coupled Power (mW)':powers}
	df = pd.DataFrame(data)
	df.to_csv('recoupling{}.csv'.format(datetime))"""


	# set y-voltage to half of max value
#     pc.set_voltage_rel('y', 0.5)
	
#     DEBUG = False
	
#     if DEBUG:
#         # Test that we can zero and set the Voltages for x,y,z
		
#         # Set the x,y,z voltages
#         print ('Setting x,y,z axes to 0V')
#         pc.set_voltage("x", 0.)
#         pc.set_voltage("y", 0.)
#         pc.set_voltage("z", 0.)
		
		 
#         # print x, y, z voltages
#         print ('x',pc.get_voltage("x"))
#         print ('y',pc.get_voltage("y"))
#         print ('z',pc.get_voltage("z"))
		
#         print('\nSleeping for 2s \n')
#         sleep(2.0)
		
#         pc.set_voltage("x", 75.)
#         pc.set_voltage("y", 75.)
#         pc.set_voltage("z", 0.)
	 
#         print ('Setting x, y, z axes to 10V, 20V, 30V')
#         print ('x',pc.get_voltage("x"))
#         print ('y',pc.get_voltage("y"))
#         print ('z',pc.get_voltage("z"))
	
#     # Increment the x-y axis by a few volts
# #     pc.jog("y", -5.0)
# #     pc.jog("x", 5.0) # increment x-voltage by 1 volt
 
#     # Set xy to half of max voltage
# #     pc.half_xy_axes()
	# pc.close_connection()



	
	
		
	
