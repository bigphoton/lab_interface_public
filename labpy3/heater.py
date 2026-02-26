from __future__ import division, print_function
import numpy as np
import sys
from time import sleep

from labpy3.powermeter import Powermeter, list_visa_instruments
import labpy3.qontrol as qontrol
import labpy3.fig as fig


class QXOutputLegacy(qontrol.Qontroller):

	'''Custom class for Legacy heater drivers firmware V1.4 - LR Aug 2017'''


	def __init__(self, *args, **kwargs):
		super(QXOutputLegacy, self).__init__(*args, **kwargs)
		self.response_timeout = 0.5
		
		# Manually set these guys
		self.n_chs = 8 
		self.vmax = 20.0		# Channel voltages (direct access)
		self.imax = 0.1			# Channel currents (direct access)
	
	def set(self, channel, voltage):
		'''Set voltage on a channel'''
		if (0 <= voltage <= self.vmax) and (0 <= channel < self.n_chs):
			self.issue_command('v', ch=channel, operator='=', value=voltage)
		else:
			print ('Voltage set must be less than {:} V'.format(self.vmax))

	def zero_all(self):
		'''Set voltages to zero on all channels'''
		for i in range(self.n_chs):
			self.set(i, 0.0)

	def get(self, channel, param='v', MAX_READS = 5):
		'''Read the voltage or current on heater driver channel'''
		if (0 <= channel < self.n_chs):
			# Send request to heater driver
			cmd = '{}{:}?\n'.format(param,channel)
			self.transmit(cmd)
			
			response = ''
			
			# Keep reading the serial port until all the data has been sent
			for _ in range(MAX_READS):
				
				read_data = self.serial_port.read(size=64).decode('utf-8')
				if not read_data:
					break
				
				response += read_data
			
			# If response length == cmd length, then response was just echoing
			# the command issued
			if len(response) == len(cmd):
				print ('No value returned from the heater driver')
				return None
			
			# Choose the truncation of the returned string
			# i.e. if units are V then truncate 2, else if units are mW/mA then 3
			c = -2 if param == 'v' else -3
			
			
			# Finally return the parsed the result
			return float(response[len(cmd):c])
		else:
			print ('Max channels number is {:}'.format(self.n_chs-1))

	def get_all(self, param='v'):
		'''Read the voltages on all channels and return a list of the values'''
		voltages = []
		for i in range(self.n_chs):
			voltages.append(self.get(i, param))
		return voltages


def scan_voltage(heater, pmeter, channel, vmin, vmax, step):
	'''Scan voltage and monitor powermeter output'''
	powers, voltages = [], np.arange(vmin, vmax+step, step)
	for v in voltages:
		heater.set(channel, v)
		powers.append(pmeter.measure())
	return np.array(powers), np.array(voltages)



if __name__ == '__main__':
	htr = QXOutputLegacy(serial_port_name = 'COM52')
	htr.set(0, 5)
