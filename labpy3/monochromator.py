from . import qontrol
from . import powermeter
from . import osa
# from . import picoharp
from .misc import open_unique_file_w_prefix
import matplotlib.pyplot as mpl
from numpy import arange
import time, os
import platform
from . import getchar

class Monochromator(qontrol.QXOutput):

	# Electrical connection channels
	ch_dir = 6 # Blue wire on current systems
	ch_step = 7 # Green wire on current systems

	# How many steps to pad to the left of our target
	antibacklash_steps = 200

	# Physical parameters
	# RS stock numbers: 778-4718 (20 tooth),  778-4809 (72 tooth)
	# Stepper: 1.8 degree per step (i.e. 360/1.8 = 200 steps per rev)
	gearing_ratio = 24. / 72.
	motor_steps_per_rev = 200
	drive_microsteps = 10
	monochrometer_nm_per_rev = 200.0

	filename = './monochromator_position.txt'

	def __init__(self, *args, **kwargs):
		super(type(self), self).__init__(*args, **kwargs)

		# Populate parameters, if provided
		for para in ['ch_dir', 'ch_step', 'antibacklash_steps', 'gearing_ratio', 'motor_steps_per_rev', 'drive_microsteps', 'monochrometer_nm_per_rev', 'home_on_del']:
			try:
				self.__setattr__(para, kwargs[para])
			except KeyError:
				continue

		if self.home_on_del is None:
			self.home_on_del = True

		self.rotor_steps_per_rev = self.motor_steps_per_rev / self.gearing_ratio * self.drive_microsteps
		self.nm_per_step = self.monochrometer_nm_per_rev / self.rotor_steps_per_rev


		self.response_timeout = 30.0
		self.set_value (self.ch_step, para='adct', new=1000)

		# State variables
		self.direction = +1
		self.step = 0

		self.make_position_file()


		self.wavelength = 0.0


		self.step_motor(-1)
		self.step_motor(+1)
	
	def make_position_file(self):
		if not os.path.exists(self.filename):
			with open(self.filename, 'w') as f:
				f.write('A, 0.0\nB, 0.0\n')

	def load_position(self):
		with open(self.filename, 'r') as f:
			data = f.readlines()

		
		if self.ch_dir == 6 and self.ch_step == 7:
			# Monochromator A
			wavelength = float(data[0].split(',')[1])
		
		elif self.ch_dir == 0 and self.ch_step == 1:
			# Monochromator B
			wavelength = float(data[1].split(',')[1])

		return wavelength

	def save_position(self):
		with open(self.filename, 'r') as f:
			data = f.readlines()

		if self.ch_dir == 6 and self.ch_step == 7:
			# Monochromator A
			data[0] = 'A, {}\n'.format(self.wavelength)

		elif self.ch_dir == 0 and self.ch_step == 1:
			# Monochromator B
			data[1] = 'B, {}\n'.format(self.wavelength)

		with open(self.filename, 'w') as f:
			for line in data:
				f.write(line)


	def __del__ (self):
		# Before being deleted, return to home
		try:
			if self.home_on_del:
				self.goto_wavelength(0.0)
		except:
			self.goto_wavelength(0.0)
		
		# Close serial port
		if self.serial_port is not None and self.serial_port.is_open:
			self.serial_port.close()



	def _step_motor (self, nstepsraw):
		"""Internal, raw step function (no backlash compensation)"""
		new_direction = +1 if nstepsraw >= 0 else -1

		if new_direction == -1:
			if self.direction != new_direction:
				self.direction = new_direction
				self.v[self.ch_dir] = 5.0
		elif new_direction == +1:
			if self.direction != new_direction:
				self.direction = new_direction
				self.v[self.ch_dir] = 0.0
		elif nstepsraw == 0:
			return

		self.set_value (self.ch_step, para='puls', new=int(abs(nstepsraw)))
		self.step += nstepsraw

	def step_motor (self, nsteps = 0):
		"""Backlash-compensated step function"""
		new_direction = +1 if nsteps >= 0 else -1

		if new_direction == -1:
			self._step_motor(nsteps - self.antibacklash_steps)
			self._step_motor(+ self.antibacklash_steps)
		else:
			self._step_motor(nsteps)


	def goto_wavelength(self, wavelength):
		'''Segmented goto_wavelength method that checks if we are using
		a big step size, if we are then it break up into smaller steps'''
		dwl = wavelength - self.wavelength
		direction = +1 if dwl > 0 else -1

		# check if were going over 100 nanometers
		if abs(dwl) > 100:
			n100steps = int(abs(dwl) // 100)
			remainder = abs(dwl) - (100*n100steps)

			# Generate list of intermediate points to visit
			wavelengths = [(i+1)*100*direction + self.wavelength for i in range(n100steps)]
			if remainder != 0.:
				wavelengths += [((n100steps)*100 + remainder)*direction + self.wavelength]
		else:
			wavelengths = [wavelength]

		# now we take those steps
		for wl in wavelengths:
			take_steps = int(round(wl/self.nm_per_step)) - self.step
			self.step_motor(take_steps)
		self.wavelength = wavelength


class DummyMonochromator(Monochromator):
	
	'''
	HOTFIX Class: inherits all methods from monochromator.Monochromator
	except the __init__ method.
	
	Instead, the COM port for the connection is passed from a previously
	instantiated Monochromator class which is used for communication.
	Hence functions from ChannelVector __init__ are also copy and pasted.
	'''
	
	
	def __init__(self, serial_port, **kwargs):
		
		self.serial_port = serial_port
		self.init_time = time.time()
		self.wavelength = 0.0
		self.home_on_del = True
		# State variables
		self.direction = +1
		self.step = 0
		self.wavelength = 0.0
		
		
		#=======================================================================
		# COPY AND PASTED FROM CHANNELVECTOR __INIT__
		#=======================================================================
		# Get our full-scale voltage (VFULL)
		self.v_full = self.issue_command('vfull', operator = '?', output_regex='([\d\.]+) V')[0][0]
		
		# Get our number of channels
		try:
			self.n_chs = int(self.issue_command('nchan', operator = '?', target_errors = [10], output_regex = '(\d+)\n')[0][0])
		except RuntimeError:
			self.n_chs = kwargs['n_chs']
		
		
		# Set up output direct access
		# These initialise themselves when they are first used (i.e. the 0 init is OK)
		
		# Voltage
		self.v = qontrol.ChannelVector([0] * self.n_chs)
		self.v.set_handle = lambda ch,val: self.set_value(ch,'v',val)
		self.v.get_handle = lambda ch,val: self.get_value(ch,'v')
		
		self.vmax = qontrol.ChannelVector([0] * self.n_chs)
		self.vmax.set_handle = lambda ch,val: self.set_value(ch,'vmax',val)
		self.vmax.get_handle = lambda ch,val: self.get_value(ch,'vmax')
		
		# Current
		self.i = qontrol.ChannelVector([0] * self.n_chs)
		self.i.set_handle = lambda ch,val: self.set_value(ch,'i',val)
		self.i.get_handle = lambda ch,val: self.get_value(ch,'i')
		
		self.imax = qontrol.ChannelVector([0] * self.n_chs)
		self.imax.set_handle = lambda ch,val: self.set_value(ch,'imax',val)
		self.imax.get_handle = lambda ch,val: self.get_value(ch,'imax')
		
		# Power
		self.p = qontrol.ChannelVector([0] * self.n_chs)
		self.p.set_handle = lambda ch,val: self.set_value(ch,'p',val)
		self.p.get_handle = lambda ch,val: self.get_value(ch,'p')
		
		#=======================================================================
		# END OF COPY PASTE
		#=======================================================================
		
		
		#=======================================================================
		# COPY AND PASTED FROM __INIT__ MONOCHROMATOR
		#=======================================================================
		for para in ['ch_dir', 'ch_step', 'antibacklash_steps', 'gearing_ratio', 'motor_steps_per_rev', 'drive_microsteps', 'monochrometer_nm_per_rev']:
			try:
				self.__setattr__(para, kwargs[para])
			except KeyError:
				continue

		self.rotor_steps_per_rev = self.motor_steps_per_rev / self.gearing_ratio * self.drive_microsteps
		self.nm_per_step = self.monochrometer_nm_per_rev / self.rotor_steps_per_rev


		self.response_timeout = 30.0
		self.set_value (self.ch_step, para='adct', new=1000)

		self._step_motor(-self.antibacklash_steps)
		self._step_motor(+self.antibacklash_steps)

		#=======================================================================
		# END OF COPY PASTE
		#=======================================================================
		



class MultiMonochromators(object):
	
	'''
	This class implements Monochromator and DummyMonochromator to run multiple
	monochromators from the same heater driver board concurrently.
	'''
 	
	def __init__(self, dirs_steps=[(6,7)], **kwargs):
		'''
		dir_steps - list of 2-tuples where the first index indicates the heater
					driver pin for the direction to geckodrive and second index
					is the pin for the step. 
		'''
 		
 		
		self.num_devices = len(dirs_steps)
 		
		self.device = []
		settings = kwargs
		for i, dir_step in enumerate(dirs_steps):
			ch_dir, ch_step = dir_step
			
			settings['ch_dir'] = ch_dir
			settings['ch_step'] = ch_step
 			
			if i == 0:
				mc = Monochromator(**settings)
				settings['serial_port'] = mc.serial_port
			else:
				mc = DummyMonochromator(**settings)
			self.device.append(mc)

		self.settings = settings
	
	def all_goto_wavelength(self, wavelength):
		for device in self.device:
			device.goto_wavelength(wavelength)
	
	def step_realtime(self, mc_index = 0, step_size = 1.0, verbose = True, home_on_del = True):
		'''
		This method allows you to step forward and backwards in the
		windows command line using "a" and "s" keys
		mc_index - (int) index of the device in the list of initialised devices
						 N.B. starts at 0
		step_size - (float) size of step taken by monochromator in nm
		'''
		self.device = []
		device = input('Which monochromator? (A, B, Both): ')
		settings = self.settings

		if device.lower() == 'a':
			ch_dir, ch_step = 0, 1
			settings['ch_step'] = ch_step
			settings['ch_dir'] = ch_dir
			mc = Monochromator(**settings)
			self.device.append( mc )
			settings['serial_port'] = mc.serial_port

		elif device.lower() == 'b':
			ch_dir, ch_step = 6,7
			settings['ch_step'] = ch_step
			settings['ch_dir'] = ch_dir
			mc = Monochromator(**settings)
			self.device.append( mc )
			settings['serial_port'] = mc.serial_port			
		else:
			print ('using both monochromators')
			#print ('WARNING: device {:} not recognised. Using monochromator A instead...'.format(device.upper()))
			ch_dir, ch_step = 0, 1
			settings['ch_step'] = ch_step
			settings['ch_dir'] = ch_dir
			mc = Monochromator(**settings)
			self.device.append( mc )

			settings['serial_port'] = mc.serial_port
			ch_dir, ch_step = 6,7
			settings['ch_step'] = ch_step
			settings['ch_dir'] = ch_dir
			mc = DummyMonochromator(**settings)
			self.device.append( mc )
		
		
		stepper = 0
		step_size = 0.2
		
		key_input = ''
		


		print('type a -> blue, s -> red, u -> update step size, c -> change monochromator, q -> quit: ')
		while key_input != 'q':
			key_input = getchar.getch()
# 			key_input = msvcrt.getch().decode('utf-8')
			
			if key_input == 'u':
				step_size = float(input('Enter new step size (nm): '))
				continue

			if key_input == 'c' and device in ['a','b']:
				self.device[0].__del__()
				# swap monochromators
				if device == 'a':
					ch_dir, ch_step = 0, 1
					device = 'b'
				else:
					ch_dir, ch_step = 6, 7
					device = 'a'
				print ('Changing to monochromator {}'.format(device.upper()))
				settings['ch_step'] = ch_step
				settings['ch_dir'] = ch_dir
				mc = Monochromator(**settings)
				self.device = [ mc ]
				settings['serial_port'] = mc.serial_port
			if key_input == 'c':
				continue
			
			if key_input == 'q':
				print ('Final wavelength was {:.2f}'.format(self.device[stepper].wavelength))
				break
			
			step = +step_size if key_input == 's' else -step_size


			current_wl = self.device[stepper].wavelength
			self.all_goto_wavelength(current_wl + step) # this moves all monochromators
			# self.device[stepper].goto_wavelength(current_wl + step) # this just moves a single device
			
			print ('Current wavelength ({:}): {:.2f}'.format(stepper, self.device[stepper].wavelength ))
		
		for i in range(len(self.device)):
			self.device[i].home_on_del = home_on_del
		
		print ('Finished OK')

	def __del__(self):
		for device in self.device:
			device.__del__()
# 		
		
def scan_monochromator (measure_func, monochromator, detector, range_nm = (-15,+15), nm_step = 0.1, antibacklash_steps = 90, aperture = 'Unspecified', unit = 'Hz', filename_suffix = ''):

	mc = monochromator
	
	meas = measure_func
	
	
	# TODO: Get units off of detector obj


	print ('Monochromator moves {:.3f} nm per step, using {:} antibacklash steps.'.format(mc.nm_per_step, mc.antibacklash_steps))


	wls = []
	powers = []


	mpl.ion()
	mpl.show()


	for current_wl in arange(range_nm[0], range_nm[1], nm_step):

		mc.goto_wavelength(current_wl)

		wls.append(current_wl)
		powers.append(meas())

		mpl.clf()
		mpl.plot(wls,powers)
		mpl.xlim(range_nm)
		mpl.xlabel('Relative wavelength (nm)')
		mpl.ylabel('Detector power ({:})'.format(unit))
		mpl.draw()
		mpl.pause(.001)



	file = open_unique_file_w_prefix('Spectrum' + filename_suffix)

	file.write('{:}, {:}\n'.format('Time', time.asctime()))
	file.write('{:}, {:}\n'.format('Anti-backlash steps', antibacklash_steps))
	file.write('{:}, {:}\n'.format('Detector description', detector))
	file.write('{:}, {:}\n'.format('Aperture', aperture))

	file.write('{0:15}, {1:15}\n'.format('Wavelength (nm)', 'Power ({:})'.format(unit)))
	for wl,pwr in zip(wls, powers):
		file.write('{0:15}, {1:15}\n'.format(wl, pwr))
	file.close()

	mc.close()

	mpl.savefig(file.name + '.pdf', bbox_inches='tight')

	return zip(wls,powers)


# This function can probably be scrapped
def scan_monochromator_osa(monochromator, OSA, range_nm = (-15,+15), nm_step = 0.1, antibacklash_steps = 90, aperture = 'Unspecified', unit = 'dBm/nm', filename_suffix = ''):
	
	if not isinstance(OSA, osa.OSAAQ6375):
		raise TypeError('Detector type is not an AQ6375 OSA')
	
	
	mc = monochromator
	print ('Monochromator moves {:.3f} nm per step, using {:} antibacklash steps.'.format(mc.nm_per_step, mc.antibacklash_steps))
	
	
	# Live updates of matplotlib
	mpl.ion()
	mpl.show()
	
	for current_wl in arange(range_nm[0], range_nm[1], nm_step):
		
		mc.goto_wavelength(current_wl)
		
		OSA.measure()
		data = osa.get_spectrum()
		
		# Convert to nanometers and separate out x,y from data
		xs = [x*10**9 for x,y in data]
		ys = [y for x,y in data]
		
		mpl.clf()
		mpl.plot(xs, ys)
		mpl.xlabel('Wavelength (nm)')
		mpl.ylabel('Detector power ({:})'.format(unit))
		mpl.draw()
		mpl.pause(.001)
		
		# save the dataset
		filename = 'Spectrum_Monochrom_rel_wl_{}_'.format(current_wl) + filename_suffix +'.txt'
		path = dated_folder(filename)
		with open(path, 'w') as f:
			f.write('Wavelength (nm)\tPower spectral density (dBm/nm)\n')
			for x, y in zip(xs, ys):
				f.write('{:.1f}\t{:.5f}\n'.format(x, y))
		mpl.savefig(filename[:len('.txt')] + '.pdf', bbox_inches='tight')


def maximise_monochromator (pm_model, pm_serial, nm_step = 0.1, antibacklash_steps = 90, niter = 20):
	"""
	To align the monochromator to a bright laser line
	"""

	pm = powermeter.Powermeter(pm_model, pm_serial, unit = 'dBm', wavelength = 2050.0, averages = 100)

	mc = Monochromator(device_id = qid, antibacklash_steps = antibacklash_steps)
	print (mc.nm_per_step)

	wl = 0
	d = +1
	prev = pm.measure()
	prev_wl = 0

	maximum = -float('inf')
	maximum_wl = 0

	global nsteps
	nsteps = 0

	def fmin(wl):
		mc.goto_wavelength(wl)
		global nsteps
		nsteps += 1
		print ('took {:} steps'.format(nsteps))
		return -pm.measure()

	print ('Maximising...')

	from scipy.optimize import minimize_scalar

	result = minimize_scalar(fmin, bounds = (-50.,50.), tol = 0.01, options = {'maxiter':niter})

	print (result)
	print ('took ',nsteps,' steps')

	mc.close()
