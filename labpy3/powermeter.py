import math
from numpy import std, array
from time import sleep
import pyvisa 
import os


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
	read_timeout = 0.5
	unit = 'W'			# {'W', 'mW', 'dBm'}
	model = None		# This is populated with the powermeter model, for handling different interfaces. Case sensitive
						# Supported models: N7747A; PM100D; PM100USB
	def __init__(self, model=None, serial=None, unit=None, wavelength=None, averages=None):
		# Find instrument corresponding to model and serial numbers on windows
		# Linux support added 06/09/19 DAS
		term_char = '\n'
		if os.name =='posix':
			rm = pyvisa.ResourceManager()
			resources = rm.list_resources()
			
			print('The resources are ' , resources)

			self.serial = serial
			pm_serial = None
			instrs = []
			
			for r in resources:
				if serial in r.split('::'):
					pm_serial = r
					instr = rm.open_resource(pm_serial, read_termination= term_char)
					print('Resource is {:}'.format(pm_serial))
				else:
					print('Serial is not associated with {:}'.format(r))
					continue
			
			instr.timeout = 2
			instr.close()
	
			self.instr = rm.open_resource(pm_serial, read_termination = term_char)
			print(self.instr)
			
			# Set up default and initialisation values
			if wavelength is not None:
				self.set_wavelength(wavelength)
			if averages is not None:
				self.set_averages(averages)
			if unit is not None:
				self.unit = unit
				
		else:
			rm = pyvisa.ResourceManager()
			serial_names=rm.list_resources()
			  
			pm_serial = None
			instrs = []
			
			for serial_name in serial_names:
				try:
					instr = rm.open_resource(serial_name, read_termination = term_char)
				except: 
					print('Caught error while opening device on {:}'.format(serial_name))
					continue
  
				instr.timeout = 2
  
				if 'model_name' not in dir(instr) or 'serial_number' not in dir(instr):
					print ('{:} is not our instrument.'.format(instr))
					instrs.append({'port':serial_name, 'model':None, 'num':None})
					continue
				mn = instr.model_name
				sn = instr.serial_number	
  
				instrs.append({'port':serial_name, 'model':mn, 'num':sn})
				instr.close()
  
				if (mn == model or model == None) and (sn == serial or serial == None):
					pm_serial = serial_name
					break
 
			# If we didn't find any matchin instrument, raise an error
			if pm_serial is None:
				raise StandardError('Unable to find device of model {0} with serial number {1}. Found devices {2}'.format(model, serial, instrs))
  
			self.instr = rm.open_resource(pm_serial, read_termination = term_char)
			self.model = self.instr.model_name
			sensor_data = self.instr.query('SYST:SENS:IDN?', delay=1).split(',')
			self.sensor = {'Name':sensor_data[0], 'Serial number':sensor_data[1], 'Calibration date':sensor_data[2]}
  
			# Set up default and initialisation values
			if wavelength is not None:
				self.set_wavelength(wavelength)

	def __repr__(self):
		return "Powermeter {model} {serial}".format(model=self.instr.model_name, serial=self.instr.serial_number)
	
	def __del__(self):
		try:
			self.instr.close()
		except:
			pass

	def measure(self, channel = 1):
		# Linux support added 06/09/19 DAS. 
		if os.name == 'posix':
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
			
		else:
			if (self.model == 'PM100D' or self.model == 'PM100USB'):
				result_W = float(self.instr.query('MEASure:POWer?'))
			elif (self.model == 'N7747A'):
				if (channel not in [1,2]):
					raise AttributeError ('Channel number for model {0} must be in [1,2]. Specified channel {1} is invalid.'.format(self.model, channel))
				result_W = float(self.instr.query('read{ch}:pow?'.format(ch = channel), delay=self.read_timeout))
			else:
				raise AttributeError('Unknown model "{0}".'.format(self.model))
	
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

	def set_wavelength(self, wl_nm):
		r = self.instr.write('sense:correction:wav {0}'.format(wl_nm))
		sleep(0.005)
		
	def get_wavelength(self):
		r = float(self.instr.query('sense:correction:wav?'))/1e-9
		return r

	def set_averages(self, n_averages):
		self.instr.write('sens:aver {0}'.format(n_averages))
		sleep(0.005)
	
	def get_statistics(self, n_counts = 100, channel = 1):
		data = []
		for _ in range(n_counts):
			power = self.measure(channel = channel)
			if not math.isnan(power):
				data.append(power)
			else:
				return {"mean" : math.nan, "stdev": math.nan,"data": []}
			sleep(0.05)
		if data:
			mean = sum(data)/len(data)
			stats = {
				"min": min(data),
				"max": max(data),
				"mean": mean,
				"stdev": std(array(data), axis=0),
				"data": data
				}
			return stats
		else:
			# only works in dBm for now set to noise floor if NaN
			stats = {
				"min": -120.0,
				"max": -120.0,
				"mean": -120.0,
				"stdev": 0.0,
				"data": []
				}
			return stats

def list_visa_instruments(term_char = '\n'):
	rm = pyvisa.ResourceManager()
	serial_names=rm.list_resources()

	pm_serial = None
	instrs = []
	for serial_name in serial_names:
		instr = rm.open_resource(serial_name, read_termination = term_char)
		instr.timeout=2

		if 'model_name' not in dir(instr) or 'serial_number' not in dir(instr):
			instrs.append({'port':serial_name, 'model':None, 'num':None})
			continue

		mn = instr.model_name
		sn = instr.serial_number

		instrs.append({'channelport':serial_name, 'model':mn, 'num':sn})
		instr.close()

	return instrs

def measure_meters(meters, n_counts = 250):
	'''
	Gets statistics for multiple powermeters by measuring each one sequentially
	-------------
	Parameters
		meters - list of instantiated Powermeter objects
		n_counts - number of integrations
	'''
	if len(meters) < 2:
		raise RuntimeError('function is for recording stats on multiple power meters')
	
	measurments = [{'data':[]} for _ in range(len(meters))]
	
	# Get data from powermeters
	for _ in range(n_counts):
		for i, meter in enumerate(meters):
			power = meter.measure()
			measurments[i]['data'].append(power)
	
	# Calculate stats
	for i in range(len(measurments)):
		raw = measurments[i]['data']
		measurments[i]["min"] = min(raw)
		measurments[i]["max"] = max(raw)
		measurments[i]["mean"] = sum(raw)/len(raw)
		measurments[i]["stdev"] = std(array(raw), axis=0)

	return measurments

if __name__ == "__main__":
#	 print('Available instruments...')
#	 print(list_visa_instruments())
#	 quit()

	pm = Powermeter(model='PM100D', unit="dBm", serial='P0028720', wavelength = 2050)
	readout = pm.measure()
	print(readout)
	pm2 = Powermeter(model='PM100USB', unit="dBm", serial='P2005655', wavelength = 2050)
	print (pm.instr)
	import time
	start = time.time()
	while abs(time.time() - start) < 100:
		print ('{:.3f}'.format(pm.measure()))
		print ('{:.3f}'.format(pm2.measure()))
		time.sleep(0.2)

	# Measure two powermeters simultaneously
#	 number of device is {:}'.format(r)# pmeter1, pmeter2 = list_visa_instruments()[0], list_visa_instruments()[1]
	# pm1 = Powermeter(model=pmeter1["model"], unit="dBm", serial=pmeter1['num'])
	# pm2 = Powermeter(model=pmeter2["model"], unit="dBm", serial=pmeter2['num'])
	# print ('PM1 {:.2f} dBm'.format(pm1.measure()))
	# print ('PM2 {:.2f} dBm'.format(pm2.measure()))
	
	
	# # Characterising devices using data from fibre beamsplitter
	# data = measure_meters([pm1, pm2])
	# print(data[0], data[1])
	
#	 number of device is {:}'.format(r)# import json
	# from misc import dated_folder
	# filename = 'IMEC_400x950_ridge_power_IO.txt'
	
	# for i, dat in enumerate(data):
	#	 jdata = json.dumps(dat, indent=4)
	#	 with open(dated_folder(filename), 'a') as f:
	#		 f.write('PM{}\n'.format(i+1)+jdata+'\n')
#	 print(pm.get_statistics(n_counts=10))


