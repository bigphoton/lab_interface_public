import qontrol
import numpy as np
import matplotlib.pyplot as mpl
from numpy import arange
import time, os

class Monochromators(object):

	# How many steps to pad to the left of our target
	antibacklash_steps = 200
	# Max voltage for all channels on the backplane for smooth operation 
	VMAX = 50 #mV
	# Microstep precision on the M2 channels
	USTEP = 8

	# Physical parameters
	# RS stock numbers: 778-4718 (20 tooth **actual one has 24 teeth go figure**),  778-4809 (72 tooth)
	# Stepper: 1.8 degree per step (i.e. 360/1.8 = 200 steps per rev)
	gearing_ratio = 24. / 72.
	motor_steps_per_rev = 200.0
	drive_microsteps = 2**USTEP
	monochrometer_nm_per_rev = 200.0

	filename = '/opt/monochromator_positions.txt'

	def __init__(self, serial_port_name = None, channel = None):

		self.mot = qontrol.MXMotor(serial_port_name = serial_port_name)
		self.mot.set_all_values(para = 'VMAX', values = self.VMAX)
		self.mot.set_all_values(para = 'USTEP', values = self.USTEP)
		self.ch = channel

		self.rotor_steps_per_rev = self.motor_steps_per_rev / self.gearing_ratio
		self.nm_per_step = round(self.monochrometer_nm_per_rev / self.rotor_steps_per_rev, 2)
		print(self.nm_per_step)

		self.response_timeout = 30.0

		self.direction = +1

		self.wavelengths = self.load_position()
		print(self.wavelengths)

	def make_position_file(self):
		if not os.path.exists(self.filename):
			with open(self.filename, 'w') as f:
				f.write('A, 0.0\nB, 0.0\nC, 0.0\nD, 0.0\n')
	
	def load_position(self):
		with open(self.filename, 'r') as f:
			data = f.readlines()

		wavelengths = np.zeros(4)

		if 0 in self.ch:
			# Monochromator A
			wavelength = float(data[0].split(',')[1])
			wavelengths[0] = wavelength
		
		elif 1 in self.ch:
			# Monochromator B
			wavelength = float(data[1].split(',')[1])
			wavelengths[1] = wavelength
		
		elif 2 in self.ch:
			# Monochromator C
			wavelength = float(data[2].split(',')[1])
			wavelengths[2] = wavelength
		
		elif 3 in self.ch:
			# Monochromator D
			wavelength = float(data[3].split(',')[1])
			wavelengths[3] = wavelength
		
		return wavelengths

	def save_position(self):
		with open(self.filename, 'r') as f:
			data = f.readlines()

		if 0 in self.ch:
			# Monochromator A
			data[0] = 'A, {}\n'.format(self.wavelengths[0])

		elif 1 in self.ch:
			# Monochromator B
			data[1] = 'B, {}\n'.format(self.wavelengths[1])

		elif 2 in self.ch:
			# Monochromator C
			data[2] = 'C, {}\n'.format(self.wavelengths[2])

		elif 3 in self.ch:
			# Monochromator D
			data[3] = 'D, {}\n'.format(self.wavelengths[3])

		with open(self.filename, 'w') as f:
			for line in data:
				f.write(line)
		
		# Close serial port
		if self.mot is not None and self.mot.is_open:
			self.mot.close()


	def step_motor (self, nsteps = 0):
		"""Backlash-compensated step function"""
		new_direction = +1 if nsteps >= 0 else -1

		if len(self.ch) == 1:
			x = self.mot.get_value(ch = self.ch[0], para = 'X')

			if new_direction == -1:
				self.mot.set_value(ch = self.ch[0], para = 'X', new = x + nsteps - self.antibacklash_steps)
				self.mot.wait_until_stopped(channels = self.ch)
				new_x = self.mot.get_value(ch = self.ch[0], para = 'X')
				self.mot.set_value(ch = self.ch[0], para = 'X', new = new_x + self.antibacklash_steps)
				self.mot.wait_until_stopped(channels = self.ch)
			else:
				self.mot.set_value(ch = self.ch[0], para = 'X', new = x + nsteps)

		elif (0 in self.ch and len(self.ch) == 2) or (2 in self.ch and len(self.ch) == 2):
			old_vals = self.mot.get_all_values(para = 'X')
			new_vals = [x+y for x, y in zip(old_vals, [0, 0, nsteps, nsteps])]
			backlash_vals = [0, 0, self.antibacklash_steps, self.antibacklash_steps]

			if new_direction == -1:
				self.mot.set_all_values(para = 'X', values = [x-y for x, y in zip(new_vals, backlash_vals)])
				self.mot.wait_until_stopped(channels = self.ch)
				intermediate_vals = self.mot.get_all_values(para = 'X')
				self.mot.set_all_values(para = 'X', values = [x+y for x, y in zip(intermediate_vals, backlash_vals)])
				self.mot.wait_until_stopped(channels = self.ch)
			else:
				self.mot.set_all_values(para = 'X', values = new_vals)
		
		else:
			print('Selected configuration of monochromator channels not supported')

	def goto_wavelength(self, wavelength):

		dwl = float(self.wavelengths[self.ch[0]] - wavelength)
		take_steps = round(dwl/self.nm_per_step, 2)
		print(take_steps)
		self.step_motor(take_steps)

		if len(self.ch) == 1:
			self.wavelengths[self.ch[0]] = wavelength
			self.save_position()

		elif (0 in self.ch and len(self.ch) == 2) or (2 in self.ch and len(self.ch) == 2):
			self.wavelengths[self.ch[0]] = wavelength
			self.wavelengths[self.ch[1]] = wavelength
			self.save_position()

		else:
			print('Selected configuration of monochromator channels not supported')		

if __name__ == "__main__":
	mono = Monochromators(serial_port_name = '/dev/ttyUSB9', channel = [2, 3])
	mono.goto_wavelength(wavelength = 2110)