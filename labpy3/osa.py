"""
For controlling Yokogawa AQ6375 wide-band OSA
Other OSA-controlling code should go in here
JWS 2017
"""

import pyvisa as visa
import re, time, os, collections
import numpy as np
# try:
# 	import labpy3.fig as fig
# 	from labpy3.misc import dated_folder
# except:
# 	import fig
# 	from misc import dated_folder



class VISAInstrument(object):
 
	def __init__(self, model = None, address = None):
		super(VISAInstrument, self).__init__()

		rm = visa.ResourceManager()

		resources = rm.list_resources()

		# print (resources)

		if model is not None:
			re_string = '.*'+str(model)+'.*'
		if address is not None:
			re_string = '.*'+str(address)+'.*'

		# Find resource with target model

		# Setup a regex to find it
		search = re.compile(re_string)

		# Loop through resources till we find it
		self.instr = None
		for resource in resources:
			# print ('Opening resource {:}'.format(resource))
			instr = rm.open_resource(resource, read_termination = '\n', write_termination = '\n')

			if model is not None:
				try:
					instr_id = instr.query('*IDN?', delay = 1).strip('\n')
				except:
					instr_id = resource
			if address is not None:
				instr_id = resource

			# print (instr_id)
			# print('  Found instrument: {:}'.format(instr_id))

			if search.match(instr_id) is None:
				instr.close()
			else:
				# print ('  Correct instrument')
				self.instr = instr
				break

		if self.instr is None:
			names = []
			for resource in resources:
				instr = rm.open_resource(resource, read_termination = '\n', write_termination = '\n')
				try:
					names.append( instr.query('*IDN?').strip('\n') )
				except:
					names.append( resource )
				instr.close()
			raise RuntimeError('Unable to find instrument with ID string matching "{:}". Available instruments were {:}.'.format(re_string, names))

	def set_serial_parameters(self, baud = 115200, parity = 'odd', flow_control = 'RTS/CTS'):
		# Flow control
		if flow_control == 'XON/XOFF':
			x = visa.constants.VI_ASRL_FLOW_XON_XOFF
		elif flow_control == 'RTS/CTS':
			x = visa.constants.VI_ASRL_FLOW_RTS_CTS
		elif flow_control == 'none':
			x = visa.constants.VI_ASRL_FLOW_NONE
		else:
			print ('Warning: Unrecognised flow control parameter, "{:}".'.format(flow_control))
			x = visa.constants.VI_ASRL_FLOW_NONE
		self.instr.set_visa_attribute(visa.constants.VI_ATTR_ASRL_FLOW_CNTRL, x)


		# Parity
		if parity == 'even':
			x = visa.constants.VI_ASRL_PAR_EVEN
		elif parity == 'odd':
			x = visa.constants.VI_ASRL_PAR_ODD
		elif parity == 'none':
			x = visa.constants.VI_ASRL_PAR_NONE
		else:
			print ('Warning: Unrecognised parity parameter, "{:}".'.format(parity))
			x = visa.constants.VI_ASRL_PAR_NONE
		self.instr.set_visa_attribute(visa.constants.VI_ATTR_ASRL_PARITY, x)



		# Baud
		if baud in [9600, 19200, 38400, 57600, 115200]:
			self.instr.set_visa_attribute(visa.constants.VI_ATTR_ASRL_BAUD, int(baud))
		else:
			raise AttributeError('Baud rate {:} is not valid.'.format(baud))
		return

	def close(self):
		self.instr.close()# Stop waiting
				

	def __del__(self):
		if self.instr.session is not None:
			self.close()
			self.instr.session = None
			
			




class OSAAQ6375(VISAInstrument):
	"""
	TODO: There is a buffer-not-flushed bug somewhere in the status reading code. -JWS
	"""
	
	def __init__(self, address = 'ASRL/dev/ttyS1::INSTR'):
#	def __init__(self, address = 'YOKOGAWA,AQ6375,91R406992,02.03\r'):
		super(OSAAQ6375, self).__init__(address)
		self.instr.timeout = 5000 # Wait at most this many milliseconds
		
		self.set_serial_parameters(baud = 115200, parity = 'odd', flow_control = 'RTS/CTS')
		
		# Catch bug in initialisation (try n times to init)
		num_tries = 3
		for i in range(num_tries):
			try:
				
				print('OSA identifies as', self.instr.query('*IDN?'))
				break
			except:
				print ('__init__ failed. Attempt {}/{}'.format(i+1, num_tries))
				if i == (num_tries - 1):
					raise
				pass

	def measure(self, centre_nm = None, span_nm = None, resolution_nm = None, n_avgs = None, sensitivity_level = None, sampling_points = 1700,timeout = 10):
		"""Trigger spectrum collection, with given parameters. Parameters set to None will be unchanged from current setting"""

		# print(resolution_nm)
		if centre_nm is not None and centre_nm > 0:
			self.instr.write(':SENS:WAV:CENT {:.3f}nm'.format(centre_nm))
		if span_nm is not None and span_nm >= 0:
			self.instr.write(':SENS:WAV:SPAN {:.3f}nm'.format(span_nm))
		if resolution_nm is not None and resolution_nm > 0:
			self.instr.write(':SENSe:BANDwidth:BWIDth:RES {:}nm'.format(resolution_nm))
		if n_avgs is not None and n_avgs > 0:
			self.instr.write(':SENS:AVER:COUN {:}'.format(int(n_avgs)))
		if sensitivity_level is not None and sensitivity_level in [0,1,2,3,4,5,6]:
			self.instr.write(':SENS:SENS {:}'.format(int(sensitivity_level)))
		if sampling_points is not None and sampling_points >= 101:
			self.instr.write('SENS:SWEep:POINts {:}'.format(int(sampling_points)))
		else:
			self.instr.write('SENS:SWEep:POINts:AUTO on')
		
		self.instr.write(':INIT:SMOD SING')
		self.instr.write('*CLS')
		self.instr.write(':INIT')
		
		# Wait for sweep to finish
		start_time = time.time()
		while (time.time() - start_time < timeout):
			status = self.instr.query(':STAT:OPER:COND?')
			try:
				status = int(status)

				if status in [1,8,9,10]:
					# Stop waiting
					# The above error codes are taken from the Operation Status register diagram on pp. 6-2 of Remote Control Manual - JWS
					break
				elif status in [0,2]:
					# Keep waiting
					pass
				else:
					raise RuntimeError()
			except:
				print ("Warning: Unrecognised OSA status: '{:}'.".format(status))
				break

			
			time.sleep(0.05)

		if time.time() - start_time >= timeout:
			print ("Warning: OSA measurement timed out.")

	def get_power_offset(self, unit = 'dBm'):
		'''Get the power offset for integrated power measurement'''
		self.instr.timeout = 120000
		# print (self.instr.query(':CALCulate:PARameter:CATegory:POW:OFFset?'))
		
		P_offset = float(self.instr.query(':CALCulate:PARameter:CATegory:POW:OFFset?'))
		P_offset = 1e-3*10**(P_offset/10) if unit == 'W' else P_offset

		return P_offset

	def set_power_offset(self, P, unit = 'dBm'):
		'''Get the power offset for integrated power measurement'''
		self.instr.timeout = 12000
		self.instr.write(':CALCulate:PARameter:CATegory:POW:OFFset {:}'.format(P))
		# print ('Set power offset to {:} dBm'.format(P))

	def get_power(self, trace_name = None, unit = 'dBm'):
		""" Get the integrated power of a trace
		trace_name in [TRA, TRB, TRC, TRD, TRE, TRF, TRG]"""
		# Store timeout
		timeout = self.instr.timeout

		self.instr.timeout = 1000

		#If trace_name is left as None, use the active trace
		if trace_name is None:
			trace_name = (self.instr.query('TRAC:ACT?').strip())[2]

		self.instr.write(':CALCulate:CATegory POWer')
		self.instr.write(':CALCulate:IMMediate')
		power = float(self.instr.query(':CALCulate:DATA?'))
		
		# convert from dBm to W
		power = 1e-3*10**(power/10) if unit == 'W' else power


		return power
		
		

	def get_spectrum(self, trace_name = None):
		"""trace_name in [TRA, TRB, TRC, TRD, TRE, TRF, TRG]"""
		# Store timeout
		timeout = self.instr.timeout

		self.instr.timeout = 120000

		# If trace_name is left as None, use the active trace
		if trace_name is None:
			trace_name = (self.instr.query('TRAC:ACT?').strip())[2]

		xs = self.instr.query(':TRACE:X? TR{:}'.format(trace_name))
		ys = self.instr.query(':TRACE:Y? TR{:}'.format(trace_name))

		self.instr.timeout = timeout
		

		xs = xs.split(',')
		ys = ys.split(',')

		for i in range(len(xs)):
			try:
				xs[i] = xs[i].replace('\x00', '')
				xs[i] = float(xs[i])
				ys[i] = ys[i].replace('\x00', '')
				ys[i] = float(ys[i])
			except:
				xs[i] = np.nan
				ys[i] = np.nan

		return [(x,y) for x,y in zip(xs,ys)]

	def get_parameter_dict(self):

		# These are <Name of property> : [(] <Command> [, <Response transformation> )]

		cmds = collections.OrderedDict([
			('Number of averages',('SENS:AVER:COUN?', lambda x: int(x))),
			('Number of spectral points','SENS:SWE:POIN?'),
			('Start wavelength (nm)',('SENS:WAV:STAR?', lambda x: float(x)*10**9)),
			('Stop wavelength (nm)',('SENS:WAV:STOP?', lambda x: float(x)*10**9)),
			('Spectral resolution (nm)',('SENS:BAND?', lambda x: float(x)*10**9)),
			('Sensitivity','SENS:SENS?'),
			('Active trace',('TRAC:ACT?', lambda x: x[2])),
			('Active trace attribute',('TRAC:ATTR?', lambda x: ['Write','Fix','Max','Min','RAvg','Calc'][int(x)])),
			('Trace rolling averages','TRAC:ATTR:RAVG?'),
			('Sample trigger input source',('TRIG:INP?', lambda x: ['Samp','Sweep','SampEnab'][int(x)])),
			('Sample trigger peak hold time','TRIG:PHOL:HTIM?'),
			('Spectral units',('UNIT:X?', lambda x: ['m','THz','cm-1'][int(x)]))
			])

		pardict = collections.OrderedDict()

		for key in cmds:
			
			cmd = cmds[key]

			if type(cmd) is tuple:
				f = cmd[1]
				cmd = cmd[0]
			else:
				f = lambda x: x

			try:
				response = self.instr.query(cmd)
				response = response.strip()
				response = f(response)
				entry = {key: response}
			except:
				entry = {key: 'Failed'}

			pardict.update(entry)

		return pardict
	
	
	def get_active_trace(self):
		return self.instr.query(':TRACE:ACTIVE?').strip()

	def set_active_trace(self, trace='A'):
		self.instr.write(':TRACE:ACTIVE TR{}'.format(trace))


	def clear_trace(self, trace_name=None):
		if trace_name is None:
			trace_name = self.active_trace()
		self.instr.write(':TRAce:DELete {:}'.format(trace_name))
	
# 	def trace_has_data(self, trace_name = None):
# 		self.instr.timeout = 120000
# 		if trace_name is None:
# 			trace_name = self.active_trace()
# 		data = self.instr.query(':TRACe:DATA:Y? {:}'.format(trace_name))
# 		if len(data) > 0:
# 			return True
# 		else:
# 			return False
	
	def attempt_osa_power(self, wavelength, osa_settings, active_spectrum = 'A'):
		# Sam's way of using the OSA as a bucket detector,
		self.measure(centre_nm = wavelength,
					span_nm = osa_settings['span_nm'],
					resolution_nm = osa_settings['resolution_nm'],
					n_avgs = osa_settings['n_avgs'],
					sampling_points = osa_settings['sampling_points'],
					timeout = osa_settings['timeout'],
					sensitivity_level= osa_settings['sensitivity_level'])
		time.sleep(0.3)
		osa_power = self.get_power(active_spectrum)
		time.sleep(0.3)
		return osa_power


	def get_osa_power(self, wavelength, osa_settings, active_spectrum = 'A'):
		# returns power in dBm
		osa_power = -9999
		try:
			osa_power = self.attempt_osa_power(wavelength, osa_settings, active_spectrum)
		except:
			try:
				osa_power = self.attempt_osa_power(wavelength, osa_settings, active_spectrum)
			except:
				osa_power = self.attempt_osa_power(wavelength, osa_settings, active_spectrum)
		return float(osa_power)


	def monochromatic_power(self, wavelength = None, resolution_nm = None, sensitivity_level = None, trace_name = None, timeout=0.75, unit='W'):
		
		if trace_name is None:
			trace_name = self.get_active_trace()
		
		self.instr.timeout = 3000
		# Custom measurement
		if wavelength is not None and wavelength > 0:
			self.instr.write(':SENS:WAV:CENT {:.3f}nm'.format(wavelength))
		if resolution_nm is not None and resolution_nm > 0:
			self.instr.write(':SENSe:BANDwidth:BWIDth:RES {:}nm'.format(resolution_nm))
		if sensitivity_level is not None and sensitivity_level in [0,1,2,3,4,5,6]:
			self.instr.write(':SENS:SENS {:}'.format(int(sensitivity_level)))
			
		self.instr.write(':SENS:AVER:COUN {:}'.format(1))
		self.instr.write(':SENS:WAV:SPAN {:.3f}nm'.format(0))
		self.instr.write('SENS:SWEep:POINts {:}'.format(1))
		
		self.clear_trace(trace_name)
		
		self.instr.write(':INIT:SMOD SING')
		self.instr.write('*CLS')
		self.instr.write(':INIT')
		
		# Get data for timeout (s) then terminate measurement and get power reading
		start_time = time.time()
		while (time.time() - start_time < timeout):
			pass
		self.instr.write(':ABORt')
		
		
# 		print ('WARNING osa.monochromatic_power: timeout {:} s is too short to acquire data!')
		power = self.measure_power(trace_name=trace_name, unit=unit)
		return power
		
if __name__ == "__main__":
	""" Demo functionality """
	
	print ("Hello,world")
	osa = OSAAQ6375(address = 'ASRL/dev/ttyS1::INSTR')
#	osa = OSAAQ6375(address = 'YOKOGAWA,AQ6375,91R406992,02.03\r')
# 	osa = OSAAQ6375(address = '/dev/bus/usb/003/069')

# 	osa.set_serial_parameters(baud = 115200, parity = 'odd', flow_control = 'RTS/CTS')
# 
	print('OSA identifies as',osa.instr.query('*IDN?'))
#	del(osa)

# 	
	osa.measure(sampling_points = 201)
	print (osa.get_power())
	del(osa)	
#	quit()# Stop waiting
				
	
#
#	print(osa.get_parameter_dict())
# 	osa.set_power_offset(P=0)
	# print(osa.get_integrated_power())
#	t = time.time()
	
# 	osa.measure(span_nm=1, sampling_points=101)
# 	print(osa.measure_power(unit='W'))
# 	print ('Regular measure took {:.3f} s'.format(time.time() - t))
	
# 	osa.clear_trace()
	
#	t = time.time()
#	print (osa.monochromatic_power(wavelength=2049, timeout=1.2))
#	print ('Hacked measure took {:.3f} s'.format(time.time() - t))
#	print ('Finished')
	
	
#	del(osa)

#	quit()

#	print ('measuring...')
#	osa.measure()
	
#	print ('saving...')
#	data = osa.get_spectrum()

#	path = 'C:\\Users\\it062703-admin\\Desktop\\Data\\Spectra\\IME05\\{}'
#	filename = '_SuperK_2000CWLFilter_I2090__TE_Spectrum.pdf'
	
	
#	xs = [x*10**9 for x,y in data]
#	ys = [y for x,y in data]
#	plot = fig.fig(xs, ys)
#	plot.y_range = (-70, max(ys)+5)

# 	cwl = 'none'
# 	other_wl = 'N/A'
#	VGA_angle = 10
#	VGA_SN = 'T1853861-4'
#	filter_type = 'Bandpass 2000 +- 250 nm'
#	background_subtracted = True
#	configuration = 'SuperK - Bandpass - LP/HWP - DUT - OSA'

#	plot.x_label = 'Wavelength (nm)'
#	plot.y_label = 'Power spectral density (dBm/nm)'
#	plot.plot(target = 'file', filename = path.format(filename))
	
#	metadata = osa.get_parameter_dict()
#	print(metadata)
#	print(type(metadata))
#	metadata['Configuration'] = configuration
# 	metadata.update( osa.get_parameter_dict() )
# 	metadata.update( [('Configuration', configuration)])
# 	metadata.update( [('Filter type', filter_type)] )
# 	metadata.update( [('VGA S/N', VGA_SN),
# 					 ('VGA angle (deg)' , VGA_angle),
# 					 ('Port in',  1),
# 					 ('Port out', 2)])
# 	metadata.update( [('Background subtracted', background_subtracted)])
	
#	plot.write_to_csv(metadata_kvps = metadata)
 	
