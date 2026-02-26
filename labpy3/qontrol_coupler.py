import pyvisa as py
import numpy as np 
import time, os
import labpy3.qontrol_new as qontrol
import labpy3.powermeter  as powermeter
#import qontrol_new as qontrol
#import powermeter  as powermeter
import random

class QontrolM2(object):

	read_timeout = 0.5
	dev_port = None

	def __init__(self, dev_port=None):

		if os.name == 'posix':
			rm = py.ResourceManager()
			resources = rm.list_resources()

			print('Resources are ', resources)
			self.dev_port = None

			for r in resources:
				r_int = r.split('::')
				if dev_port in r_int[0].split('/'):
					q_dev_port = '/dev/'+dev_port
					self.instr = qontrol.MXMotor(serial_port_name = q_dev_port)
					print('Resource is {:}'.format(q_dev_port))
				else:
					print('Resource is not  {:}'.format(r_int[0]))
					continue

		else:

			print('Unsupported OS')
			return

	def backlash_test(self, ch, del_x, bl_comp, n):

		ss = del_x/n
		x0 = self.instr.get_value(ch, para = 'X')

		print('Channel X set to: {}'.format(x0))
		steps = np.arange(x0, x0+del_x+ss, ss)

		for x in steps:
			self.instr.set_value(ch, para = 'X', new = x+bl_comp)
			self.instr.wait_until_stopped(channels = [ch])
			x_int = self.instr.get_value(ch, para = 'X')
			self.instr.set_value(ch, para = 'X', new = x_int-bl_comp)
			self.instr.wait_until_stopped(channels = [ch])
			x_new = self.instr.get_value(ch, para = 'X')
			print('X set to: {}'.format(x_new))
			time.sleep(2)

	def z_stomp(self, del_z, n_iterations, pm_tap, pm_tap_t, pm_raw, pm_raw_t, coupled):

		# Initialise 2 thorlabs photodiodes 
		pm_tap = powermeter.Powermeter(model=pm_tap_t, 
                                unit="dBm", 
                                serial=pm_tap, 
                                wavelength = 2050)
		pm_struct = powermeter.Powermeter(model=pm_raw_t, 
                                unit="dBm", 
                                serial=pm_raw, 
                                wavelength = 2050)

		# Get starting z absolute position
		z = self.instr.get_value(2, para = 'X')
		print('z is set to {}'.format(z))

		# Define lists to hold our data
		positions = []
		pwrs_tap = []
		pwrs_struct = []

		# Loop through z-positions starting from the coupled position and record powers 
		if coupled == False:
			for n in range(n_iterations):
				print('Iteration {}'.format(n+1))
				self.instr.set_value(2, para = 'USTEP', new = 7)
				self.instr.set_value(2, para = 'VMAX', new = 100)
				self.instr.set_value(2, para = 'X', new = z-del_z)
				self.instr.wait_until_stopped(channels = [2])
				p_tap = pm_tap.measure()
				p_raw = pm_struct.measure()
				pos = self.instr.get_value(2, para = 'X')
				positions.append(pos)
				pwrs_tap.append(p_tap)
				pwrs_struct.append(p_raw)
				print('Coupled')
				print('Tap power:{}dBm, Struct power:{}dBm, Z position:{}'.format(p_tap, p_raw, pos))

				z = self.instr.get_value(2, para = 'X')
				self.instr.set_value(2, para = 'USTEP', new = 4)
				self.instr.set_value(2, para = 'VMAX', new = 800)
				self.instr.set_value(2, para = 'X', new = z+del_z)
				self.instr.wait_until_stopped(channels = [2])
				p_tap = pm_tap.measure()
				p_raw = pm_struct.measure()
				pos = self.instr.get_value(2, para = 'X')
				positions.append(pos)
				pwrs_tap.append(p_tap)
				pwrs_struct.append(p_raw)
				print('Uncoupled')
				print('Tap power:{}dBm, Struct power:{}dBm, Z position:{}\n'.format(p_tap, p_raw, pos))

				z = self.instr.get_value(2, para = 'X')

		return positions, pwrs_tap, pwrs_struct

	def lateral_z_stomp(self, del_y, del_z, n_y_step, pm_tap, pm_tap_t, pm_raw, pm_raw_t, coupled, repeats, randomise):
		bl_comp = 5
                # Initialise 2 thorlabs photodiodes 
		pm_tap = powermeter.Powermeter(model=pm_tap_t, 
                                unit="dBm", 
                                serial=pm_tap, 
                                wavelength = 2050)
		pm_struct = powermeter.Powermeter(model=pm_raw_t, 
                                unit="dBm", 
                                serial=pm_raw, 
                                wavelength = 2050)

                # Get starting z absolute position
		z = self.instr.get_value(2, para = 'X')
		print('z is set to {}'.format(z))

                # Define lists to hold our data
		positions_y = []
		positions_z = []
		pwrs_tap = []
		pwrs_struct = []

		y = self.instr.get_value(1, para = 'X')
		print('y is set to {}'.format(y))
		ys = np.linspace(y-del_y/2., y+del_y/2., n_y_step)
		ys = np.repeat(ys, repeats)
		if randomise == True:
			random.shuffle(ys)
		print(ys)

		self.instr.set_value(1, para = 'USTEP', new = 7)
		self.instr.set_value(1, para = 'VMAX', new = 100)

                # Loop through z-positions starting from the coupled position and record powers with backlash compensation in y 
		if coupled == False:
			for n in range(len(ys)):
				print('Iteration {}'.format(n+1))
				self.instr.set_value(1, para = 'X', new = ys[n]+bl_comp)
				self.instr.wait_until_stopped(channels = [1])
				y_int = self.instr.get_value(1, para = 'X')
				self.instr.set_value(1, para = 'X', new = y_int-bl_comp)
				self.instr.wait_until_stopped(channels = [1])
				y_new = self.instr.get_value(1, para = 'X')
				print('y is at {}'.format(y_new))
				time.sleep(1)

				self.instr.set_value(2, para = 'USTEP', new = 7)
				self.instr.set_value(2, para = 'VMAX', new = 100)
				self.instr.set_value(2, para = 'X', new = z-del_z)
				self.instr.wait_until_stopped(channels = [2])
				p_tap = pm_tap.measure()
				p_raw = pm_struct.measure()
				pos_y = self.instr.get_value(1, para = 'X')
				pos_z = self.instr.get_value(2, para = 'X')
				positions_y.append(pos_y)
				positions_z.append(pos_z)
				pwrs_tap.append(p_tap)
				pwrs_struct.append(p_raw)
				print('Coupled')
				print('Tap power:{}dBm, Struct power:{}dBm, Y position:{}, Z position:{}'.format(p_tap, p_raw, pos_y, pos_z))

				z = self.instr.get_value(2, para = 'X')
				self.instr.set_value(2, para = 'USTEP', new = 4)
				self.instr.set_value(2, para = 'VMAX', new = 800)
				self.instr.set_value(2, para = 'X', new = z+del_z)
				self.instr.wait_until_stopped(channels = [2])
				p_tap = pm_tap.measure()
				p_raw = pm_struct.measure()
				pos_z = self.instr.get_value(2, para = 'X')
				positions_y.append(pos_y)
				positions_z.append(pos_z)
				pwrs_tap.append(p_tap)
				pwrs_struct.append(p_raw)
				print('Uncoupled')
				print('Tap power:{}dBm, Struct power:{}dBm, Y position:{}, Z position:{}\n'.format(p_tap, p_raw, pos_y, pos_z))

				z = self.instr.get_value(2, para = 'X')

		self.instr.set_value(1, para = 'X', new = y)

		return positions_y, positions_z, pwrs_tap, pwrs_struct



if __name__ == '__main__':

	m2 = QontrolM2(dev_port = 'ttyUSB4')
#	m2.z_stomp(del_z = 50, n_iterations = 10, pm_tap = 'P2005655', pm_tap_t = 'PM100USB', pm_raw = 'P0028720', pm_raw_t = 'PM100D', coupled = False)
#	m2.backlash_test(ch = 1, del_x = 1, bl_comp = 3, n = 20, ustep = 7, vmax = 100)
