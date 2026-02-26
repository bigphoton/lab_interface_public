

import serial, re, time
from collections import deque as fifo
from random import shuffle
from serial.tools import list_ports



class arroyo(object):
	"""
	Super class which handles serial communication with arroyo 5240.
	
		serial_port = None					Serial port object
		serial_port_name = None				Name of serial port, eg 'COM1' or '/dev/tty1'
		response_timeout = 0.050			Timeout for response or error to commands
	"""

	serial_port = None						# Serial port object
	serial_port_name = None					# Name of serial port, eg 'COM1' or '/dev/tty1'
	baudrate = 38400						# Serial port baud rate (signalling frequency, Hz)
	response_timeout = 0.200				# Timeout for RESPONSE_OK or error to set commands


	def __init__(self, *args, **kwargs):
		#Initialiser.
		# Get arguments from init
		# Populate parameters, if provided
		
		for para in ['serial_port_name', 'response_timeout', 'baudrate']:
			try:
				self.__setattr__(para, kwargs[para])
			except KeyError:
				continue

			
		if 'serial_port_name' in kwargs:

			self.serial_port = serial.Serial(self.serial_port_name, self.baudrate, timeout=self.response_timeout)
	
			
		else:
			raise AttributeError('At least serial_port_name must be specified on Arroyo initialisation.')
		
		# Set a time benchmark
		self.init_time = time.time()
		print ('\nConnected to Arroyo Temperature Controller on serial port {0}\n'.format(self.serial_port_name))
	
	
	def __del__(self):
		"""
		Destructor.
		"""
		# Close serial port
		if self.serial_port is not None and self.serial_port.is_open:
			self.serial_port.close()
	
	def transmit (self, command_string):
		"""
		Low-level transmit data method.
		"""
		# Ensure serial port is open
		if not self.serial_port.is_open:
			self.serial_port.open()
		
		# Write to port
		self.serial_port.write(command_string.encode('utf-8'))

	
	
	def receive (self):
		"""
		Low-level receive data method which also checks for errors.
		"""
		# Ensure serial port is open
		if not self.serial_port.is_open:
			self.serial_port.open()
		
		# Read from port
		lines = []
		errs = []
		
		# Check if there's anything in the input buffer
		while self.serial_port.in_waiting > 0:
			# Get a line from the receive buffer
			line = self.serial_port.readline().decode('utf-8')
			lines.append(line)
		
		# Add any errors we found to our log
		for err in errs:
			self.log_append(type='err', id=err['id'], ch=err['ch'], desc=err['desc'])
		
		return (lines, errs)


	def wait (self, seconds=0.0):
		"""
		Do nothing while watching for errors on the serial bus.
		"""
		start_time = time.time()
		while time.time() < start_time + seconds:
			self.receive()


	def arroyo_set_T(self,T):
		if 0<=T<=100:
			self.transmit('\nTEC:T {0: 4.4f}\n'.format(T))	
		else:
			raise RuntimeError('Temperature not in acceptable range 0 < T < 100 deg C')

		return None

		
	def arroyo_get_T(self):

		timeout=0.6
		starttime = time.time()
		
		self.transmit('\rTEC:T?\r')	
		
		
		lines=[]
		errs=[]
		
		while (time.time() - starttime < timeout) and (len(lines)==0):
			
			lines,errs  = self.receive()
		
		
		return float(lines[0])

	
class ComboSource(arroyo):

	timeout = 0.6

	def transmit (self, command_string):
		"""
		Low-level transmit data method.
		"""
		# Ensure serial port is open
		if not self.serial_port.is_open:
			self.serial_port.open()
		
		command_string = '\r' + command_string + '\r'
		# Write to port
		self.serial_port.write(command_string.encode('utf-8'))

	def recv(self):
		lines, errs = [], []
		starttime = time.time()

		while (time.time() - starttime < self.timeout) and (len(lines)==0):
			lines,errs  = self.receive()

		if errs:
			print ('WARNING: The following errors occured')
			for err in errs:
				print (err)

		return lines

	def lsr_status(self):
		'''Check to see if the laser is on'''
		self.transmit('LAS:OUT?')
		status = int(self.recv()[0])
		return status

	def tec_status(self):
		'''Check to see if the TEC is on'''
		self.transmit('TEC:OUT?')
		status = int(self.recv()[0])
		return status

	def tec_on(self):
		isOn = self.tec_status()
		if not isOn:
			self.transmit('TEC:OUT 1')
			time.sleep(self.timeout)

	def tec_off(self):
		self.transmit('TEC:OUT 0')
		time.sleep(self.timeout)

	def on(self):
		'''Turn the laser on'''
		isOn = self.lsr_status()
		if not isOn:
			self.tec_on()
			self.transmit('LAS:OUT 1')
			time.sleep(5.0)
 
	def off(self):
		'''Turn the laser off'''
		isOn = self.lsr_status()
		if isOn:
			self.transmit('LAS:OUT 0')
			time.sleep(self.timeout)


	def get_T(self):
		'''Return the TEC temperature in degrees celcius'''
		self.transmit('TEC:T?')
		T = float(self.recv()[0])
		return T

	def set_T(self, T):
		'''Set the temperature in degrees celcius'''
		minT, maxT = 0., 40.
		if minT <= T <= maxT:
			self.transmit('TEC:T {:.2f}'.format(T))
			resp = self.recv()
		else:
			print ('WARNING: Did not set temperature, outside of min max range [{:.2f},{:.2f}]'.format(minT, maxT))

	def get_I(self):
		'''Get the laser diode current in milliamps'''
		self.transmit('LAS:I?')
		I = float(self.recv()[0])
		return I

	def set_I(self, I):
		'''Set the laser diode current in milliamps'''
		minI, maxI = 0.0, 120
		if minI <= I <= maxI:
			self.transmit('LAS:I {:.2f}'.format(I))
			resp = self.recv()
			time.sleep(self.timeout)
		else:
			print ('WARNING: Did not set diode current, outside of min max range [{:.2f},{:.2f}]'.format(minI, maxI))


if __name__ == '__main__':
	import numpy as np
	import powermeter
	import fig, collections



	#lsr = ComboSource(serial_port_name='COM16')
	#lsr.set_T(16.00)
	#lsr.set_I(101.2)
	## lsr.on()
	## print (lsr.get_T())
	## print (lsr.lsr_status())
#
	#current_vs_power = True
#
	#if current_vs_power:
#
	#	pm_serial = 'P0011491'
	#	configuration = 'QCL - MC(B) - PC - 2:1 Fibre BS - PM'
#
	#	path = '/Users/it062703-admin/Dropbox/SWIR/Experiments/Soton340nm/QCL_Power/'
	#	filename = path + 'Current_vs_optical_power'
#
#
	#	metadata = collections.OrderedDict({'Configuration':configuration})
	#	metadata.update({'Powermeter': pm_serial})
	#	metadata.update( {'TEC (deg)' : 16.0})
#
#
	#	pm = powermeter.Powermeter(model='PM100D', unit="W", serial=pm_serial)
#
	#	currents = np.linspace(0, 120, 121)
	#	transmissions = []
#
	#	for I in currents:
	#		lsr.set_I(I)
	#		transmissions.append(pm.measure())
	#		time.sleep(0.4)
#
	#	lsr.off()
	#	transmissions = np.array(transmissions)
#
#
	#	plot = fig.fig(currents, transmissions*1000)
	#	plot.x_label = 'Current (mA)'
	#	plot.y_label = 'Optical Power (mW)'
	#	plot.plot(target = 'file', filename = filename + '.pdf')
	#	plot.write_to_csv(filename = filename + '.csv', metadata_kvps = metadata)






