import ctypes as ct
import time, platform, os


_PLATFORM = platform.system()
if  _PLATFORM == 'Linux':
	print(os.path.join(os.path.dirname(__file__),"epos", 'libEposCmd.so.5.0.1.0'))
	print(os.path.exists(os.path.join(os.path.dirname(__file__),"epos", 'libEposCmd.so.5.0.1.0')))
	print(os.path.exists(os.path.join(os.path.dirname(__file__),"phlib_32.so")))
	phdll = ct.cdll.LoadLibrary(os.path.join(os.path.dirname(__file__),"phlib_32.so"))
#	dllfn = os.path.join(os.path.dirname(__file__), 'phlib.so')
#	phdll = ct.CDLL(dllfn, mode = ct.RTLD_GLOBAL) 

	ph_pref = 'PH'
	
	hhdll = None
	hh_pref = 'HH'
	
elif _PLATFORM == 'Windows':
	# Picoharp DLL
	phdll = ct.windll.phlib64
	ph_pref = 'PH'
	
	
	# Hydraharp DLL
	hhdll = ct.WinDLL('hhlib64.dll')
	hh_pref = 'HH'
	
else:
	print ('platform not recongised... terminating')
	exit()

TTREADMAX = 131072
DEFAULT_RESOLUTION = 4e-12

class PicoHarp (object):
	
	targ_phlib_v = '3.0'	# Target Picoharp library version
	targ_hhlib_v = '3.0'	# Target Hydraharp library version
	histchan = 65536		# PicoHarp 300. TODO: Read this from the device.
	
	histogram = None		# Filled with histogram data if present
	singles = None
	device_serial=None

	ZCMIN = 0
	DISCRMIN = 0
	
	verbose = False

	
	def __init__(self,device_serial=None, **kwargs):
		'''
		Keyword arguments:
			- mode (string) in ['histogram', 'T2', 'T3']
			- binning (int) power of 2 indicating resolution (i.e. 0 = 1x base, 1 = 2x base, 2 = 4x base etc.)
		device_serial
		'''
		
		
		if _PLATFORM == 'Linux':
			libs_to_load = [('PH',phdll,self.targ_phlib_v,'Picoharp')]
		else:
			libs_to_load = [('PH',phdll,self.targ_phlib_v,'Picoharp'), ('HH',hhdll,self.targ_hhlib_v, 'Hydraharp')]
		
		
		for swprefix, swlib, targ_lib_v, lib_name in libs_to_load:
			string = ct.create_string_buffer(b'\0' * 128)
			result = getattr(swlib,swprefix+'_'+'GetLibraryVersion')(string)
			lib_v = string.value.decode('utf8')
			if lib_v != targ_lib_v:
				print ('{libname} library version ({0}) does not match target library version ({1}) do not match!'.format(lib_v, targ_lib_v, libname=lib_name))
		
		
		# Open device
		
		if 'mode' in kwargs.keys():
			self.mode = kwargs['mode']
			if self.mode == 'histogram':
				PH_Mode = 0
			elif self.mode == 'T2':
				PH_Mode = 2
			elif self.mode == 'T3':
				PH_Mode = 3
			else:
				print ('picoharp.__init__: Mode {} not recognised... using histogram instead')
				PH_Mode = 0
				self.mode = 'histogram'
		else:
			PH_Mode = 0
			self.mode = 'histogram'

		PH_SyncDivider = 1
		PH_Mode = 0 # Histogramming mode
		HH_RefSource = 0 # Internal clock for hydraharps

		# Our naive strategy: open the first device we find.
		self.devidx = -1
		self.swlib = phdll
		self.swprefix = 'PH'
		# We use the following strategy to be lib-agnostic:
		#  lib.prefix_SomeCommand()
		#   becomes
		#  getattr(lib,prefix+'_'+'SomeCommand')
		
		if _PLATFORM == 'Linux':
			libs_to_load = [(ph_pref,phdll)]
		else:
			libs_to_load = [(ph_pref,phdll), (hh_pref,hhdll)]
		

		for prefix,lib in libs_to_load:
			for i in range(8):
				result = getattr(lib,prefix+'_'+'OpenDevice')(i, string)

				if result == 0:
					self.devidx = i
					self.swlib = lib
					self.swprefix = prefix

					serialstr = string.value.decode('utf8')

					# Initialise picoharp
					print ('Initialising...', end = '')
					if lib is hhdll:
						result = getattr(lib,prefix+'_'+'Initialize')(self.devidx, PH_Mode, HH_RefSource)
					else:
						result = getattr(lib,prefix+'_'+'Initialize')(self.devidx, PH_Mode)
					if result != 0:
						raise RuntimeError('Initializing PicoHarp failed with error code {0}'.format(result))
					print (' done')


					HW_Model = ct.create_string_buffer(b'\0' * 128)
					HW_PartNo = ct.create_string_buffer(b'\0' * 128)
					HW_SerialNo = ct.create_string_buffer(b'\0' * 128)
					HW_Version = ct.create_string_buffer(b'\0' * 128)

					result += getattr(lib,prefix+'_'+'GetHardwareInfo')(self.devidx,HW_Model, HW_PartNo, HW_Version)
					result += getattr(lib,prefix+'_'+'GetSerialNumber')(self.devidx,HW_SerialNo)

					#SC edit to allow multiple picoharps to be used at once. 07/12/21
					if device_serial is not None: #If the keyword arg exists (sn been passed)
						print('Looking for S/N: {}, found S/N: {}'.format(device_serial, HW_SerialNo.value.decode('utf8')))
						if str(device_serial) != str(HW_SerialNo.value.decode('utf8')):
							print('Identified Picoharp is not the correct serial No. Trying again...')
							continue
						else:
							self.model = HW_Model.value.decode('utf8')
							self.serial_number = HW_SerialNo.value.decode('utf8')
							print ('Found device: {0} v{2}, serial number {1}'.format(self.model,self.serial_number, HW_Version.value.decode('utf8')))
					else:
						self.model = HW_Model.value.decode('utf8')
						self.serial_number = HW_SerialNo.value.decode('utf8')
						print ('Found device: {0} v{2}, serial number {1}'.format(self.model,self.serial_number, HW_Version.value.decode('utf8')))


					# Calibrate
					print ('Calibrating...', end = '')
					result += getattr(lib,prefix+'_'+'Calibrate')(self.devidx)
					print (' Done')


					if result != 0:
						getattr(lib,prefix+'_'+'CloseDevice')(self.devidx)
						raise RuntimeError('Setting up PicoHarp failed. Device closed.')
					
					self._binning = 0


					break

				getattr(lib,prefix+'_'+'CloseDevice')(i)

		if self.devidx == -1:
			raise RuntimeError('No PicoHarp device found.')
		if not hasattr(self, 'model'):
			raise RuntimeError('No PicoHarp device found.')

		# Get the number of input channels
		if self.swprefix is hh_pref:
			ninp = ct.c_int(0)
			getattr(self.swlib,self.swprefix+'_'+'GetNumOfInputChannels') (self.devidx, ct.byref(ninp))
			self.ninputs = ninp.value
		else:
			self.ninputs = 2
		# ALL VALUES IN mV
		if self.swprefix == 'PH':
			# taken from phdefin.h
			self.ZCMAX = 20
			self.DISCRMAX = 800
		elif self.swprefix == 'HH':
			# taken from hhdefin.h
			self.ZCMAX = 40
			self.DISCRMAX = 1000

		# Set the internal zero cross voltage and channel thresholds (mV) class parameters
		if 'zero_cross' in kwargs.keys():
			for ZC in kwargs['zero_cross']:
				if not self.ZCMIN <= ZC <= self.ZCMAX:
					raise ValueError('Zero cross voltages must be in the interval [%s, %s]' % (self.ZCMIN, self.ZCMAX))
			self._zero_cross = kwargs['zero_cross']
		else:
			self._zero_cross = [10]*self.ninputs

		if 'thresholds' in kwargs.keys():
			for DISCR in kwargs['thresholds']:
				if not self.DISCRMIN <= DISCR <= self.DISCRMAX:
					raise ValueError('Threshold discrimination voltages must be in the interval [%s, %s]' % (self.DISCRMIN, self.DISCRMAX))
			self._thresholds = kwargs['thresholds']
		else:
			self._thresholds = [70]*self.ninputs

		# Finally set these on the PicoHarp/HydraHarp
		i = 0
		for thresh, zcr in zip(self._thresholds, self._zero_cross):
			self.set_threshold(channel = i, threshold = thresh, zero_cross = zcr)
			i += 1


	#===========================================================================
	# def cmd(self, command_string, *args):
	# 	return getattr(self.swlib, self.swprefix+'_'+command_string)(self.devidx, *args)
	#===========================================================================



	def __repr__(self):
		return "PicoQuant {model} {serial}".format(model=self.model, serial=self.serial_number)


	def __del__(self):
		getattr(self.swlib,self.swprefix+'_'+'CloseDevice')(self.devidx)
		print ('Device closed.')
# 		exit(0)
	
	
	
	def stop_measurement(self):
		getattr(self.swlib,self.swprefix+'_'+'StopMeas')(self.devidx)

	def start_measurement(self, t_acq_ms=5000, buffer_size = 4096):
		
		#=======================================================================
		# if self.mode != 'histogram':
		# 	# dostuff
		# 	# PH_ReadFiFo
		# 	pass
		#=======================================================================

		try:
			if self.mode == 'histogram':
				print ('Starting measurement...')
				# Start a measurement
				self.t_acq_ms = t_acq_ms
				result = getattr(self.swlib,self.swprefix+'_'+'ClearHistMem') (self.devidx, 0)
				result += getattr(self.swlib,self.swprefix+'_'+'StartMeas') (self.devidx, self.t_acq_ms)
				if result != 0:
					print ('Start failed with error code',result)
				
				self.get_histogram()
				

			if self.mode in ['T2', 'T3']:
				print ('TTTR Mode {}'.format(self.mode))
				
				# Define a ctypes array for our buffer
				buffer = (ct.c_uint32 * buffer_size)()
				
				# Cast to pointer array so that dtype is compatible with picoharp TTTR mode 
				pbuffer = ct.cast(buffer, ct.POINTER(ct.c_uint32))
				
				# Some arbitrarily picked numbers 
				# TODO: what should these be?
				n_tags_to_read = 512 
				nactual = ct.c_int(1024)
				pnactual = ct.pointer(nactual) 
				
				print ('Init ctypes...')
				
				if n_tags_to_read > buffer_size:
					raise RuntimeError('Number of TTTR tags must be < than buffer size')
				
				tags = []
				is_complete = -1
				start = time.time()
				TIMEOUT = 5
				
				print ('Reading TTTR buffer...')
				
				while is_complete != 0:
					is_complete = getattr(self.swlib, self.swprefix+'_'+'ReadFiFo')(self.devidx,
																			pbuffer,
																			n_tags_to_read,
																			pnactual
																			)
					print ('is_complete', is_complete)
					
					if time.time() - start > TIMEOUT:
						is_complete = False
						break
				
				if is_complete != False:
					print ('done')
					print (buffer)
					
					
			
			
		except:
			self.stop_measurement()
			raise
		
				
		print ('Measurement finished')
		# Keep that house clean!
		self.stop_measurement()
		print ('done++')

	def check_measurement(self):
		t = ct.c_double()
		result = getattr(self.swlib,self.swprefix+'_'+'GetElapsedMeasTime') (self.devidx, ct.byref(t))
		t_elapsed_ms = t.value

		if t_elapsed_ms >= self.t_acq_ms:

			# Stop measurement (do housekeeping)
# 			getattr(self.swlib,self.swprefix+'_'+'StopMeas')(self.devidx)
			self.stop_measurement()

			# Get histogram
			self.get_histogram()

		return t_elapsed_ms

	def get_histogram(self):
		# Get histogram
		chcount = (ct.c_uint * self.histchan)()
		getattr(self.swlib,self.swprefix+'_'+'GetHistogram')(self.devidx, chcount, 0)
		self.histogram = []
		for i in range(self.histchan):
			self.histogram.append(chcount[i])
		return self.histogram


	def get_singles(self):
		rate = ct.c_int(0)

		self.singles = [0.0 for i in range(self.ninputs)]
		for ch in range(self.ninputs):
			result = getattr(self.swlib,self.swprefix+'_'+'GetCountRate')(self.devidx, ch, ct.byref(rate))
			if (result != 0):
				print ('picoharp.get_singles: Warning: Unable to obtain singles on channel {0}.'.format(ch))
				# Try to flush out junk from picoharp 
				self.clear_memory()
				time.sleep(1)
			else:
				self.singles[ch] = rate.value

		return self.singles

	def get_zero_cross(self, channel):
		'''Return the zero cross voltage in mV'''
		return self._zero_cross[channel]

	def get_threshold(self, channel):
		'''Return the discrimination threshold voltage in mV'''
		return self._thresholds[channel]

	def set_threshold(self, channel, threshold = None, zero_cross = None):
		'''Set the discrimination threshold and zero cross voltages in mV'''
		if threshold is None:
			threshold = self._thresholds[channel]
		else:
			threshold = int(threshold)
		if zero_cross is None:
			zero_cross = self._zero_cross[channel]
		else:
			zero_cross = int(zero_cross)

		if not self.DISCRMIN <= threshold <= self.DISCRMAX:
			raise ValueError('Threshold discrimination voltage %s was not in the interval [%s, %s]' % (threshold, self.DISCRMIN, self.DISCRMAX))

		if not self.ZCMIN <= zero_cross <= self.ZCMAX:
			raise ValueError('Zero cross voltages must be in the interval [%s, %s]' % (self.ZCMIN, self.ZCMAX))

		result = getattr(self.swlib,self.swprefix+'_'+'SetInputCFD')(self.devidx, channel, threshold, zero_cross)
		if (result != 0):
			print ('picoharp.set_threshold: Warning: Unable to set threshold {:} zero_cross {:} on channel {:}.'.format(threshold, zero_cross, channel))

		self._thresholds[channel] = threshold
		self._zero_cross[channel] = zero_cross
		
		# Need to wait longer here for PicoHarp voltage threshold to set
		# before next measurement is taken
		time.sleep(0.25)
		

	def get_sync(self):

		# If we're on a hydraharp, get sync, otherwise return 0
		rate = ct.c_int(0)
		if self.swlib is hhdll:
			result = getattr(self.swlib,self.swprefix+'_'+'GetSyncRate')(self.devidx, ct.byref(rate))
			if result != 0:
				print ('Warning: Picoharp.get_sync: Sync returned with error {:}'.format(result))
			return rate.value
		else:
			raise RuntimeError ('Error: PicoHarp.get_sync: GetSyncRate not available on this hardware.')


	def stream_singles(self, time_s = 10.0, averaging_window_length = 10):

		t = 0
		import time, collections
		singlechans = [collections.deque(maxlen = averaging_window_length) for i in range(self.ninputs + 1)]
		avgs = [i for i in range(len(singlechans))]
		
		start_time = time.time()
		while ((time.time() - start_time) < time_s):
			time.sleep(1.0/averaging_window_length)
			self.get_singles()
			print ('({: 6.1f}s) '.format(time_s - (time.time() - start_time) + 0.1), end = '')
			for i in range(len(self.singles)):
				singlechans[i].append(self.singles[i])
				avgs[i] = sum(singlechans[i])/float(len(singlechans[i]))
				if avgs[i] > 1.0:
					print ('Ch{i}: {r: 5.1e}, '.format(i=i, r=avgs[i]), end = '')

			# Get the sync signal
			singlechans[i+1].append(self.get_sync())
			avgs[i+1] = sum(singlechans[i+1])/float(len(singlechans[i+1]))
			print ('Sync: {r: 5.1e}, '.format(r=avgs[i+1]))

	
	#===========================================================================
	# NEW METHODS BASED OFF PICOQUANT GITHUB IMPLEMENTATIONS
	#=========================================================================/home/ds17377/anaconda3/lib/python3.7/site-packages/thorpy/comm/port.py==
	
	
	def get_error_string(self, retcode, funcName):
		'''
		Get error code from the picoharp/hydraharp device
		'''
		errorString = ct.create_string_buffer(b"", 40)
		errorCode = ct.c_int(retcode)
		errRetcode = getattr(self.swlib,self.swprefix+'_'+'GetErrorString') (errorString, errorCode)
		
		if errRetcode == 0:
			print ("PH_%s error %d (%s). Aborted." % (funcName, retcode,\
	              errorString.value.decode("utf-8")))
		else:
			print ('PH_'+funcName + ' error {:}'.format(retcode))
			print ('PH_GetErrorString failed to read error from string buffer. Aborting.')

		
	def tryfunc(self, retcode, funcName, measRunning = False):
		'''
		Run function as first argument with return code determining if we clean
		up and print error message
		'''
		
		if self.verbose:
			print ('{:}_{:}() returned {:}'.format(self.swprefix, funcName, retcode))
		
		if retcode < 0:
			# Get the error string feedback from the picoharp
			self.get_error_string(retcode, funcName)
			
			# If mid measurement stop the measurment for housekeeping
			if measRunning:
				self.stop_measurement()
			
			# close the device(s)
			self.__del__()
			exit()
	
	def set_binning(self, binning):
		'''
		The binning code corresponds to The binning code corresponds to:
			0 = 1x base resolution,
			1 = 2x base resolution,
			2 = 4x base resolution,
			3 = 8x base resolution,
		'''
		
		binning = int(binning)
		funcName = 'SetBinning'
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), ct.c_int(binning)),
			funcName,
			measRunning = False
			)
		
		self._binning = binning
		
	def get_binning(self):
		'''
		Return the current binning code of the picoharp
		'''
		return self._binning
	

	def get_base_resolution(self):
		'''
		Return the resolution of the histogram or T3 data in ps
		
		TODO: THIS FUNCTION TIMES OUT AND EXITS THE SCRIPT USING DEFAULT OF 4ps
		
		'''
		
# 		base_resolution = self.get_base_resolution()
		resolution = ct.c_double()
		
		funcName = 'GetBaseResolution'
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), ct.byref(resolution)),
			funcName,
			measRunning = False
			)
		
		return resolution.value
	
	def get_resolution(self):
		'''
		Return the resolution of the picoharp bin size in ps
		'''
		
		resolution = ct.c_double()
		
		funcName = 'GetResolution'
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), ct.byref(resolution)),
			funcName,
			measRunning = False
			)
		
		return resolution.value
	
	def set_delay(self, delay_ps):
		'''
		Set delay between channels 0 and 1 in range -99999 to 99999 ps
		'''
		
		delay = int(delay_ps)
		
		funcName = 'SetSyncOffset'
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), ct.c_int(delay)),
			funcName,
			measRunning = False
			)
		
	
	def clear_memory(self):
		'''
		Clear picoharp memory
		'''		
		funcName = 'ClearHistMem'
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), ct.c_int(0)),
			funcName,
			measRunning = False
			)

	
	def _start_measurement(self, t_acq_ms):
		'''
		Clear memory and start measurement
		'''
		# correctly cast start measurement

		if t_acq_ms < 0:
			print ('Warning: PH_StartMeas - acquisition time of {:} ms not valid, measuring for 1000 ms'.format(t_acq_ms))
			t_acq_ms = 1000
		
		
		funcName = 'StartMeas'
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), ct.c_int(t_acq_ms)),
			funcName,
			measRunning = False
			)

	
	def _stop_measurement(self):
		
		funcName = 'StopMeas'
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx)),
			funcName,
			measRunning = False
			)

		
	def ctc_status(self):
		'''
		Return CTC status
		'''
		
		ctcDone = ct.c_int()
	
		funcName = 'CTCStatus'
					
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), ct.byref(ctcDone)),
			funcName,
			measRunning = True
			)
		
# 		if self.verbose:
# 			print ('{}_CTCStatus = {:}'.format(self.swprefix, ctcDone.value))
		
		return ctcDone.value
	
	def time_elapsed(self):
		'''
		Return the time elapsed in seconds
		'''
		elapsed = ct.c_double()
	
		funcName = 'GetElapsedMeasTime'
					
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), ct.byref(elapsed)),
			funcName,
			measRunning = True
			)
		
		return elapsed.value/1000
		
	
	def wait_until_complete(self, int_time_s, completion_bar = True):
		'''
		Run until Picoharp returns a non zero status
		'''
		
		if completion_bar:
			# set up our notifications
			percent_interval_notify = 5
			p = 0
			notifications = []
			while p < 100:
				p += percent_interval_notify
				notifications.append(p)
		
		while self.ctc_status() == 0:
			time.sleep(0.25)
			if completion_bar:
				elapsed = self.time_elapsed()
				percent_complete = (elapsed/int_time_s)*100
				
				if percent_complete > notifications[0]:
					print ('Time elapsed: {:10.2f} s, {:10.0f} %'.format(elapsed, percent_complete), end = '\r')
					notifications.pop(0)

			
	
	def _get_histogram_data(self):
		'''
		Pull the histogram data from the Picoharp
		'''
		
		chcount = (ct.c_uint * self.histchan)()
		
		funcName = 'GetHistogram'
		self.tryfunc(
			getattr(self.swlib,self.swprefix+'_'+funcName) (ct.c_int(self.devidx), chcount, ct.c_int(0)),
			funcName,
			measRunning = False,
			)
		
		histogram = []
		
		for i in range(self.histchan):
			histogram.append(chcount[i])
		
		return histogram
	
	
	def make_histogram(self, int_time_s, completion_bar = True):
		'''
		Whole measurement loop
		'''
		
		print ('-'*50)
		print ('Running histogram for {:} s'.format(int_time_s))
		print ('-'*50)
		
		if self.mode != 'histogram':
			print ('make_histogram error: Picoharp not initialised to histgram mode... aborting')
			return
		
		self.clear_memory()
		self._start_measurement(int_time_s*1000)
		self.wait_until_complete(int_time_s = int_time_s, completion_bar = completion_bar)
		self._stop_measurement()
		
		print ('-'*50)
		print ('Measurement complete!')
		print ('-'*50)
		
		hist = self._get_histogram_data()
		return hist
	
	


if __name__ == '__main__':
	ph = PicoHarp(device_serial = 1020873, mode = 'histogram', thresholds=[65, 58])
#	ch0 = []
	for i in range(600000):
		print( ph.get_singles() )
		time.sleep(0.1)
	quit()
# 	print(ph.get_singles())
# 	ph.verbose = False
# 	ph.stream_singles(120.0)
# 	print(ph.get_sync())
	
#	ph.set_binning(0)
#	ph.set_delay(-99999)
	
# 	ch = 0
# 	thresholds = [100]
# 	ph.set_threshold(channel = 0, threshold = thresholds[0])
# 	ph.set_threshold(channel = 1, threshold = thresholds[0])
# 	
#	hist = ph.make_histogram(int_time_s = 10, completion_bar = True)
	
#	res = ph.get_resolution()*1e-3
	
	
#	import numpy as np
#	import matplotlib.pyplot as plt
#	bins = np.arange(0, len(hist)*res, res)
#	plt.hist(bins, len(bins), weights = hist, histtype='step')
#	plt.xlabel('Time (ns)')
#	plt.ylabel('Counts')
# 	plt.xlim([0, 180])
#	plt.show()

	
	
# 	ph.start_measurement()
	
# 	for _ in range(1):
# 		# test the threshold setting
# 		for i in range(1):
# 			ph.set_threshold(channel = ch, threshold = thresholds[i])
# 			print ('\n\nSetting threshold to {:.2f} mV on channel {}\n'.format(thresholds[i], ch))
# 			for _ in range(5):
# 				print ("PicoHarp Singles: ", ph.get_singles()[ch])
# 				time.sleep(0.1)
