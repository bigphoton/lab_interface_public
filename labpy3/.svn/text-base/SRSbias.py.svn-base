#! /bin/python
'''Adapted from cqp detetector server to turn bias getter/setter into an object'''

import serial
import time
import sys
import re

# Don't change me!
baud = 9600
timeout = 0.05


class SRS(object):

	def __init__(self, port = 'COM31', n_ports = 8):

		# establish serial connection
		self.ser = serial.Serial(port, baud, timeout=timeout)
		self.n_ports = n_ports

		self.tx_hist = []
		self.rx_hist = []

		# Refresh our serial ports
		self.ser.close()
		self.ser.open()


	def send (self, string, port):
		# Port-targetting serial commands
		s = 'SNDT {:},"{:}"\n'.format((port-1)%8 + 1, string).encode('utf-8')
		self.ser.write(s)
		self.tx_hist.append(s)
		time.sleep(timeout)


	def send_reset (self, port):
		# Port-targetting serial reset command (flush device serial buffer etc.)
		s = 'SRST {:}\n'.format((port-1)%8 + 1).encode('utf-8')
		self.ser.write(s)
		self.tx_hist.append(s)
		time.sleep(timeout)

	def flsh (self, port):
		# Flush port serial buffers
		s = 'FLSH {:}\n'.format((port-1)%8 + 1).encode('utf-8')
		self.ser.write(s)
		self.tx_hist.append(s)
		time.sleep(timeout)
		
	def recv (self, port, nbytes = 10):
		s = 'GETN?  {:},{:}\n'.format((port-1)%8 + 1, nbytes).encode('utf-8')
		self.ser.write(s)
		self.tx_hist.append(s)
		time.sleep(timeout)
		try:
			out = self.ser.read(100)
		except:
			out = 'nil'
		self.rx_hist.append(out)
		return out

	def get_bias(self, port):
		# Ask for port voltage
		self.send("VOLT?", port)
		resp = self.recv(port, 20)
		# If we cant figure out what the port responded with, assume its off
		try:
			v = float(resp.decode('utf-8').split('\n')[1].strip())
		except:
			v = 0.0
		return v

	def set_bias(self, port, voltage):

		if not -2.0 < voltage < 2.0:
			print ('Please set the voltage to an interval between -2 V to +2 V')
			return

		# Flush port buffers to avoid spurious previous commands
		self.flsh(port)

		self.send("VOLT {:}".format(voltage), port)
		time.sleep(timeout)
		
		# # Read back the port voltage next
		# v = self.get(port)
		# return v


	def unlatch(self, port=None, voltage=None, verbose = True):
		# If no port was specified, unlatch all ports
		if targ_port == None:
			ports_to_unlatch = range(1,n_ports+1)
		else:
			ports_to_unlatch = [targ_port]

		# Get port bias voltages

		for port in ports_to_unlatch:
			# Flush port buffers to avoid spurious previous commands
			self.flsh(port)
			
			# Set or get bias, as requested
			if voltage is not None:
				# Set port voltage
				self.set(voltage, port)
				time.sleep(0.1)
				# Read back the port voltage next
			
			if verbose:
				print ('Port {:} has Voltage {:.3f}V'.format(port, self.get(port)))
			

	def get_voltage(self, port, channel):

		# Flush port buffers to avoid spurious previous commands
		self.flsh(port)

		# Ask for the channel voltage on port (i.e. slot on the SRS system)
		self.send("VOLT? {}, 1".format(channel), port)
		resp = self.recv(port, 100)
		# If we cant figure out what the port responded with, assume its off
		try:
			r = re.findall('(?:#\d*)([\s|-][\d\.]+)',resp.decode('utf-8'))[0]
			v = float(r)
		except:
			v = 0.0
			print ('get_voltage: Unable to parse return value "{:}". Returning 0.'.format(resp))
		return v

	def get_temperature(self, port, channel):
		
		# If we cant figure out what the port responded with, assume its off
		maxtries = 20
		while maxtries > 0:
			self.send("TVAL? {}\n".format(channel), port)
			time.sleep(0.2)
			resp = self.recv(port, 30).decode('utf-8').strip()
			try:
				r = re.findall('(#\d{4})([\d\.E+-]+)*',resp)
				T = float(r[0][1])
				if T > 350.0:
					raise RuntimeError()
				break
			except:

				self.flsh(port)
				time.sleep(timeout)
				self.send_reset(port)

				T = 0.
				maxtries -= 1
				time.sleep(0.2)

		if maxtries == 0:
			raise RuntimeError('Temperature reading timed out!')
		return T
	
	def turn_on(self, port):
		'''Turn on the voltage source'''
		string = 'OPON'
		self.send(string, port)
		
	def turn_off(self, port):
		'''Turn off the voltage source'''
		string = 'OPOF'
		self.send(string, port)
	
	def __del__(self):
		try:
			self.ser.close()
		except:
			pass			





if __name__ == '__main__':

	import datetime
	import fig
	print('Opening SRS...')
	b = SRS()
	
	# print ('turning off')
	# b.turn_off(3)
	# time.sleep(3)
	# print ('turning on')
	# b.turn_on(3)
	# quit()
	
	filename = r"C:\Users\it062703-admin\Dropbox\SWIR\Experiments\Apparatus\Detectors\Temperature\tempvoltlog_cooldown.csv" # This gets auto datestamped, made unique

	headings = ["Timestamp", "Time since start (s)", "T4K (K)", "T40K (K)", "V1 (V)", "V2 (V)", "I12 (A)", "V3 (V)", "V4 (V)", "I34 (A)"]

	temp_port = 7
	volt_port = 5
	t4k_chan = 2
	t40k_chan = 3

	detector_names = ["Ch 1 (1550)","Ch 2 (1550)"]

	dwell_time = 20
	pressure = 4E-5	# Fill this in
	shunt_resistance = 100E3 # Fill this in; for measurement of crit temp

	print('Setting up file...')
	filename = fig.write_to_csv([], filename, metadata_kvps = {"Pressure (hPa)":pressure, "Temperature monitor port":temp_port, "T4K channel":t4k_chan, "T40K channel":t40k_chan, "Shunt resistance (Ohm)":shunt_resistance, "Voltage port":volt_port, "Detectors under test":detector_names, "Bias Voltage": 0.75}, top_labels = headings)

	file = open(filename, "a")
	print ('Writing to file "{:}"'.format(filename))

	t_start = time.time()
	print('Looping (kill to finish)...')
	while True:
		date = str(datetime.datetime.utcnow())
		file.write(date)
		file.write(",")
		file.write(str(time.time() - t_start))
		file.write(",")
		try:
			t4k = str(b.get_temperature(temp_port,t4k_chan))
			file.write(t4k)
			file.write(",")
			t40k = str(b.get_temperature(temp_port,t40k_chan))
			file.write(t40k)
			print ("Written",[t40k,t4k],"@", date)
		except:
			file.write("-1,-1")
			print ("Caught temp error","@", date)

		file.write(",")
		try:
			vs = [b.get_voltage(volt_port, ch) for ch in [1,2,3,4]]

			file.write(str(vs[0]))
			file.write(",")
			file.write(str(vs[1]))
			file.write(",")
			file.write(str(abs(vs[0]-vs[1])/shunt_resistance))
			file.write(",")

			file.write(str(vs[2]))
			file.write(",")
			file.write(str(vs[3]))
			file.write(",")
			file.write(str(abs(vs[2]-vs[3])/shunt_resistance))

			print ("Written voltages",vs,"@", date)
		except:
			file.write("-1,-1,0,-1,-1,0")
			print ("Caught volt error","@", date)

		file.write("\n")
		file.flush()
		time.sleep(dwell_time)

	file.close()


# 	print(b.get_voltage(5, 1))

	# for _ in range(3):
	# 	try:
	# 		print('T4K  = {:.3f} K'.format(b.get_temperature(temp_port, t4k_chan)))
	# 		break
	# 	except:
	# 		print ('no response...')
	# 		time.sleep(5)
			
	# for _ in range(3):`	
	# 	try:
	# 		print('T40K = {:.3f} K'.format(b.get_temperature(temp_port, t40k_chan)))
	# 		break
	# 	except:
	# 		print ('no response...')
	# 		time.sleep(5)

	# # 	time.sleep(60)
	# # for i in range(1,b.n_ports+1):
	# # 	print (i, b.get(i))
	# pass