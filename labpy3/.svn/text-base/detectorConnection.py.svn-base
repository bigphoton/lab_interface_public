# -*- coding: utf-8 -*-
"""
Created on Tue Oct 04 13:21:27 2016

@author: jk5430
@modified_by: ej15947
"""
from __future__ import division

import time
import socket
import json, requests, re

class mysocket:
	'''
	demonstration class only
	  - coded for clarity, not efficiency
	'''

	def __init__(self,
				sock = None, 
				channels = [], 
				coincidence = [], 
				biases = [], 
				delay = [], 
				window = 256,
				timeout = None,
				user_name = "Unnamed labpy3 user"):
		"""
		Initialisation
		Note: removed superfluous setup parameters, which were just junked here. - JWS 07/2017
		"""
		
		self.channels = channels
		self.coincidence = coincidence
		self.thresholds = biases
		self.delay = delay
		self.window = window
		self.user_name = user_name
		
		
		self.need_setup = 1
		self.timeout = timeout
		
		if sock is None:
			self.sock = socket.socket(
			socket.AF_INET, socket.SOCK_STREAM)
			self.sock.settimeout(timeout)
		else:
			self.sock = sock
			
		# Set timeout for socket operations.
		# If timeout = None (the default), socket will hang forever. - JWS
		self.sock.settimeout(timeout)
		

	def send_setup(self, verbose = 0):
		'''
		Send JSON encoded settings to detector server
		'''
		
		message = json.dumps(self.current_setup)
		self.send(message)
		
		if verbose:
			print ("------------------- sending setup ----------------------")
			print (message)
			print ("--------------------------------------------------------")
 
	def connect(self, host, port):
		self.sock.connect((host, port))

	def send(self, msg):
		totalsent = 0
		while totalsent < len(msg):
			sent = self.sock.send(bytes(msg[totalsent:].encode("utf-8")))
			if sent == 0:
				raise RuntimeError("socket connection broken")
			totalsent = totalsent + sent

	def recv(self, msglen, timeout = 30, verbose = 0):
		chunks = []
		bytes_recd = 0
		
		start_time = time.time()
		
		while (bytes_recd < msglen) and (time.time() < start_time + timeout):
			chunk = self.sock.recv(min(msglen - bytes_recd, 2048))
			if chunk == '':
				raise RuntimeError("socket connection broken")
			done = 0
			end = 0
			items_found = 0
			# Look for { ... } pairs, and consider them to be complete messages
			while not done and (time.time() < start_time + timeout):
				start = chunk.find('{'.encode("utf-8"), end);
				if (start >= 0):
					end = chunk.find('}'.encode("utf-8"), start)
					if (end >= 0):
						json_str = chunk[start:end+1]
						json_data = json.loads(str(json_str,"utf-8"))
#						 print (json_data)
						if json_data["type"] == "setup":
							self.handle_setup(json_data)
						items_found += 1
						chunks.append(json_data)
						if verbose > 0:
							print ('Packet received: {:}'.format(json_data['type']))
						if verbose > 2:
							print ('  {:}'.format(json_data))
					else:
						done = 1
				else:
					done = 1
			bytes_recd = bytes_recd + len(chunk)
			if verbose > 1:
				print ('Found {:} items in {:} bytes ({:} total).'.format(items_found, len(chunk), bytes_recd))
		
		if time.time() >= start_time + timeout:
			print ('Warning: mysocket.recv: Receive operation timed out after {:} s. {:} bytes were received.'.format(timeout, bytes_recd))
		
		return chunks
	
	def receive_packet(self, timeout = 10):
		"""
		Experimental method for getting the next packet.
		JWS 07/2017
		"""
		start_time = time.time()
		
		recd_string = ''
		
		got_start = False

		# Set socket receive timeout
		self.sock.settimeout(timeout)
		
		# Search for { and }, timeout if not found quick enough
		while time.time() < start_time + timeout:
			# Receive a byte from the socket
			byte = self.sock.recv(1)
			if byte == '':
				raise RuntimeError("Socket connection broken.")
			
			# Change from bytes to strings
			char = byte.decode('utf-8')
			
			
			# If we haven't found the packet start yet, then if this is the start, note it
			if not got_start and char == '{':
				got_start = True
			
			# If we've already found the packet start, record data
			if got_start:
				recd_string += char
				
				# If we've just found the packet end, then break
				if recd_string[-1] == '}':
					break
		
		# Restore old global timeout value
		self.sock.settimeout(self.timeout)

		# Convert the string to a dict, via JSON
		json_data = json.loads(recd_string)
		
		return json_data
	
	def close(self):
		self.sock.close()

	def set_channels(self):
		
		if self.channels != None:
			active_channel_bits = sum(1 << (chan - 1) for (chan) in self.channels)
			self.current_setup["active_channels"] = active_channel_bits
		
		for i in range(len(self.channels)):
			chan = self.channels[i]
			
			if self.thresholds != None:
				self.current_setup["input_threshold_volts"][chan - 1] = self.thresholds[i]
			if self.delay != None:
				self.current_setup["channel_delay_ns"][chan - 1] = self.delay[i]

	def add_coincidence(self, channels, coincidence_window_ns):
		co_channel_mask = sum(1 << (chan - 1) for (chan) in channels)
		self.current_setup["coincidence_channels"].append(co_channel_mask)
		self.current_setup["coincidence_windows_ns"].append(coincidence_window_ns)

		
	def add_histogram(self, histogram_channels, histogram_window_ns):
		co_histogram_mask = sum(1 << (chan - 1) for (chan) in histogram_channels)
		
		self.current_setup["histogram_channels"] = co_histogram_mask
		self.current_setup["histogram_windows_ns"] = histogram_window_ns
		self.send_setup()
		
###### Here's where you set the number of channels, etc.
	def handle_setup(self, setup_object):
		self.current_setup = setup_object

		if (self.need_setup):
			self.current_setup["user_name"] = self.user_name
			self.current_setup["user_platform"] = "python3"
#			 self.current_setup["poll_time"] = 1.0
			self.need_setup = 0

			# "I want data from channels 7, 15 and 16, with voltages -0.2 and delay 0ns"
			self.set_channels()
			
			# "I want coincidences on channel 7 and 15, with 256 window"
			self.add_coincidence(self.coincidence, self.window)

			self.send_setup()
	
	def update_timing_window(self, integration_time):
		if self.need_setup:
			self.recv(1024)
		else:
			self.current_setup['poll_time'] = integration_time
			self.send_setup()
			
	#===========================================================================
	# def process_singles(self, msgbytes, channel, signal_search=False):
	#	 '''
	#	 Depricated method use self.singles() instead
	#	 '''
	#	 data = self.recv(msgbytes)
	#	 counts, time_diff, times = [], [], []
	#	 for d in data:
	#		 if d['type'] == 'counts':
	#			 if signal_search:
	#				 return d['counts'][channel-1]/d['span_time']
	#			 elif d['time'] not in times:
	#				 times.append(d['time'])
	#				 time_diff.append(d['span_time'])
	#				 counts.append(d['counts'][channel-1])
	#	 
	#	 normalised_counts = []
	#	 for c, t in zip(counts, time_diff):
	#		 normalised_counts.append(float(c)/float(t))
	#	 
	#	 if normalised_counts:
	#		 counts_Hz = sum(normalised_counts)/len(normalised_counts)
	#		 return counts_Hz
	#	 else:
	#		 return 0
	#===========================================================================
		
	def singles(self, channels, inttime=1.0, msgbytes=2048, timeout = 10, return_span = False):
		'''
		Integrate the singles counts per second for an arbitrary number of
		channels
		--------
		:channels:
			list or tuple of ints, or an int specifying the channel(s) to
			integrate singles for
		:inttime:
			positive float - total time to integrate for
		:msgbytes:
			positive int - size of message in bytes to recieve from websocket 
		:timeout:
			positive float - time out time in seconds
		'''
			
		# Check for correct datatypes
		if isinstance(channels, (list, tuple)):
			num_channels = len(channels)
			singles = [0]*num_channels
		elif isinstance(channels, int):
			num_channels = 1
			singles = [0]
			channels = [channels]
		else:
			raise TypeError('channels arg must be a list, tuple or int')
		
		if not isinstance(msgbytes, int):
			try:
				msgbytes = int(msgbytes)
			except:
				raise TypeError('msgbytes arg must be an int')
			
		
		reltime = 0.
		attempts = 0
		MAX_ATTEMPTS = 10
		
		start_time = time.time()
		
		while (reltime < inttime) and (time.time() < start_time + timeout):
			
			# Attempt to handle errors from the socket not responding
			try:
				# get our data from the socket
				data = self.recv(msgbytes, timeout = timeout)
				if not data:
					continue
				attempts = 0
			except:
				attempts += 1
				if attempts < MAX_ATTEMPTS:
					print ('An error occurred... trying again (attempt {}/{})'.format(attempts, MAX_ATTEMPTS))
				else:
					print ('Maximum number of tries reached... quitting')
					self.__del__()
					raise
				continue
			
			# loop through the data acquired
			for i in range(len(data)):
				
				# check the datatype
				if data[i]['type'] == 'counts':
					
					# now loop through every channel and add the number of singles
					for j in range(num_channels):
						channel = channels[j] - 1
						singles[j] += data[i]['counts'][channel]
						
					# add to our total time integrated for
					reltime += data[i]['span_time']
					
					
		
		if time.time() >= start_time + timeout:
			print ('Warning: mysocket.singles: Receive operation timed out after {:} s.'.format(timeout))
		
		
#		 print ('singles:',singles, 'integration time:', reltime, 'counts/s',[single/reltime for single in singles])
		if not return_span:
			return [single/reltime for single in singles]
		else:
			return singles, reltime

	def __del__(self):
		try:
			self.close()
		except:
			pass
		
def integrate(ms, msgbytes, channels,  inttime):
	singles = [0,0]
	coincidence = 0.
	reltime = 0.00000001
	

#	 message = 'setup'
#	 ms.send(message)
	
	# print('Recieving data')
	# data = ms.recv(int(msgbytes/4))
	# print (len(data))
#	 print('reltime\t\tsingles[0]\tsingles[1]\tcoincidence')
	
	while (reltime < inttime):
		data = ms.recv(msgbytes)
		datlen = len(data)
#		 print (len(data))
		# while len(data) < 8: #ensure that we actually got something
			# print('Recieving data')
			# data = ms.recv(msgbytes)
			# print (len(data))
		
		for i in range(1,datlen-1):
			if data[i]['type']=='counts':
				if len(data[i]['coincidence'])==1:
					singles[0]   +=  data[i]['counts'][channels[0] - 1]
					singles[1]   +=  data[i]['counts'][channels[1] - 1] 
					coincidence  +=  data[i]['coincidence'][0]
					reltime		 +=  data[i]['span_time']
			
#		 print('{0: 6.2f}\t\t{1: 6.0f}\t\t{2: 6.0f}\t\t{3: 6.2f}' .format(reltime, singles[0]/reltime,  singles[1]/reltime,  coincidence/reltime))	
	
	return [reltime, singles[0]/reltime,  singles[1]/reltime,  coincidence/reltime]
	



class Detectotron(mysocket):
	"""
	Superclass to encapsulate details of using detector server.
	JWS 07/2017
	Example usage:
	  det = Detectotron(channels = [5, 6], coincidences = [5,6], gate_width_ns = 5)
	  print (det.integrate(0.5)['counts'])
	"""
	
	
	def __init__(self, 
				user_name,
				channels = None,
				thresholds = None,
				coincidences = [], 
				delay = None,
				gate_width_ns = 10,
			    histogram_window_ns = None,
				timeout = None, 
				TCP_IP = 'det.phy.bris.ac.uk', 
				TCP_PORT = 8080):
		
		self.TCP_IP = TCP_IP
		super(Detectotron, self).__init__(timeout = timeout,
										  channels = channels,
										  coincidence = coincidences,
										  window = gate_width_ns,										  
										  delay = delay,
										  biases = thresholds,
										  user_name = user_name,
										  )
		
		
		self.connect(TCP_IP, TCP_PORT)
		self.update_timing_window(gate_width_ns)
		
		# Cycle the setup 10 times until we get a setup packet
		for i in range(10):
			self.send('setup')
			packet = self.receive_packet()
			# print ('received packet of type "{:}"'.format(packet['type']))
			if packet['type'] == 'setup':
				break
		
		new_setup = packet
		
		new_setup["user_name"] = user_name
		new_setup["user_platform"] = "python3"
		
		self.current_setup = new_setup
		self.set_channels()
		
		# "I want coincidences on channel 7 and 15, with 256 window"
		self.add_coincidence(self.coincidence, self.window)
		
		if histogram_window_ns is not None:
			self.add_histogram(self.coincidence, histogram_window_ns)
			self.hist_window = histogram_window_ns
		self.send_setup()
		
		
	def __del__(self):
		self.close()
		
	def set_delay(self, channels, delays):
		'''Set the delay of channels'''
		
		if isinstance(channels, int):
			channels = [channels]
		if isinstance(delays, (int, float)):
			delays = [delays]
		
		if not len(channels) == len(delays):
			print ('detectorConnection.Detectotron.set_delay Warning: channel/delay lists have different lengths')
			return 0 
		
		for chan, delay in zip(channels, delays):
			self.current_setup["channel_delay_ns"][chan - 1] = delay
		self.send_setup()
		
		return 1


	def get_bias(self, bias_control_channel, verbose=False):
		'''Get bias voltage'''
		
		# Note the bias_control_channel is not the same as the detectotron server channel
		command = '/detector_admin.php?cmd=bias_get&channel={}'.format(int(bias_control_channel))
		response = requests.post('http://'+self.TCP_IP + command)._content.decode('utf-8')
		
		if verbose: print(response)
		
		REGEX = '\"(.*)\\n\"'
		match = re.findall(REGEX, response)
		
		if match:
			return float(match[0])
		else:
			print ('No bias data for channel {} returned from the server.'.format(bias_control_channel))
		
	
	
	def set_bias(self, bias_control_channel, voltage, verbose=False):
		'''Set bias voltage'''
		if not -2.0 < voltage < 2.0:
			print ('Please set the voltage to an interval between -2 V to +2 V')
			return
		
		# Note the bias_control_channel is not the same as the detectotron server channel
		command = '/detector_admin.php?cmd=bias_set&channel={}&voltage={}'.format(bias_control_channel, voltage)
		requests.post('http://'+self.TCP_IP + command)
		
		if verbose: print('Bias voltage on channel {} set to {:.3f} V'.format(bias_control_channel, self.get_bias(bias_control_channel)))


	def integrate(self, inttime = 1.0, verbose = 0, flush = 1):
		"""
		Experimental
		Integrate for a time, return singles and coincidences from that time.
		Currently bugged and only reliably integrates for 1 second. To integrate
		for longer use the iintegrate() method
		
		:inttime: integration time in seconds
		"""
		
		# Iterate until we get a sensible actual integration time (close to the requested one)
		actual_inttime = 0
		while (0.8 > actual_inttime/inttime) or (actual_inttime/inttime > 10.0):
			
			if flush:
				# Flush the buffer
				tries = 0
				self.send("counts")
				while tries < 10:
					tries += 1
					try:
						packet = self.receive_packet(timeout = 0.1)
						if verbose:
							print (" Received type {:}".format(packet['type']))
						if packet['type'] == 'counts':
							break
					except:
						if verbose:
							print (" No packet")
						continue
					# TODO: We should figure out a way to check that we are at the latest packet
				
				if verbose:
					print ('Flushed {:} packets before measuring'.format(tries))
			
				# this is the integrating time (blocking)
				time.sleep(inttime - 0.25 if inttime > 0.25 else inttime)
			
			# get the integrated data
			tries = 0
			
			self.send("counts")
			
			while tries < 200:
				tries += 1
				packet = self.receive_packet(timeout = 3)
				if packet['type'] == 'counts':
					break

			actual_inttime = packet['span_time']
			
		if verbose:
			print ('Tried {:} packets before finding counts'.format(tries))
			print ('Counts of {:} in {:} s'.format(sum(packet['counts']), packet['span_time']))
		
		return {'counts':packet['counts'], 
				'coincidences':packet['coincidence'], 
				'actual_time':packet['span_time'], 
				'poll_time':packet['delta_time']}
	
	def iintegrate(self, inttime, verbose = 0):
		'''Integrate packets in packets of 1 second from the detector server, no flushing'''
		int_packet = None
		actual_time = 0.
		start = time.time()
		
		print ('Integrating for {:} seconds'.format(inttime))
		
		while actual_time < inttime:
			
			if int_packet is None:
				# If packet is uninitialised take raw data from packet
				int_packet = det.integrate(1, verbose, 0)
			else:
				# Otherwise add values to floats/arrays
				packet = det.integrate(1, verbose, 0)
				for k, v in packet.items():
					if isinstance(v, float):
						int_packet[k] += v
					else:
						for i,x in enumerate(v):
							int_packet[k][i] += x
							
			actual_time = int_packet['actual_time']
			print ('Completion : {:4.0f} %'.format((actual_time/inttime)*100))
		
		print ('Took {:4.1f} s. done.'.format(time.time() - start))
		return int_packet
					
	
	def get_histogram(self, inttime):
		'''Get an integrated histogram from Waterloo box'''
		
		print ('Starting histogram acquisition...')
		print ('Integrating for {:} s'.format(inttime))
		
		if self.hist_window is None:
			print ('detectorConnection.get_histogram() error: histogram_window_ns not set')
			return None, None
		
		# Find poll time
		self.send('counts')
		poll_time = det.receive_packet()['poll_time']
		if poll_time == 0.0:
			self.update_timing_window(1.0)
			poll_time = 1.0
		
		import numpy as np
		
		# Number of times to request histogram counts
		n = int(inttime/poll_time) + 1
		start = time.time()
		
		# print something at these percentage completion
		percent_notify = 5
		p = int(100/percent_notify)
		notifications = [[False, i*percent_notify] for i in range(1, p)]
		notifications.reverse()
		
				
		histogram = None
		for i in range(n):
			# Get raw packet
			self.send('counts')
			packet = self.receive_packet()
			
			# If packet contains histogram data add it to the summed array
			if 'histogram_counts' in packet:
				all_hists = packet['histogram_counts']
				for h in all_hists:
					if h:
						if histogram is None:
							histogram = h
						else:
							for i in range(len(h)):
								histogram[i] += h[i]
						break
			
			
			# Print completion			
			t = time.time()
			completion = ((t - start)/float(inttime))*100
			
			for p, notify in enumerate(notifications):
				is_complete, percentage_notify = notify
				if (not is_complete) and (completion > percentage_notify) and completion < 100:
					print ( '{:3.0f} % complete ({:8.0f} s remaining)'.format(completion, inttime*(100 - completion)/100))
					notifications.pop()
					break
				
			
			time.sleep(poll_time)
		
		print ('done')
		
		# Calculate the delays bins based on the histogram window
		delays = np.linspace(-self.hist_window/2, +self.hist_window/2, len(histogram))
			
		return delays, histogram

if __name__ == '__main__':
	
	hist_window = 150
	
	det = Detectotron(user_name = 'SWIR',
					channels = [12, 13],
					coincidences = [12, 13],
					histogram_window_ns = hist_window,
					)
	
	t = 5
	
	# Integrate for inttime seconds in 1 second increments
	print (det.iintegrate(inttime=10))
	
	exit()
	delays, histogram = det.get_histogram(inttime = t)
	
	if histogram and True:
		import fig, collections, powermeter
		path = r'C:\Users\it062703-admin\Dropbox\SWIR\Experiments\CORN05\Passive\OpticalLithography\FWM\g2 0.64cm Spiral 490x340nm histogram'
		
		
		plot = fig.fig(delays, histogram)
		plot.x_label = 'Delay (ns)'
		plot.y_label = 'Total coincidences'
		plot.plot(target = 'file', filename = path + r'\histogram.pdf')
		
		
		data = []
		for line in zip(delays, histogram):
			data.append(line)
		
		ispm_model = 'PM100D'
		ispm_serial = 'P0011491'
		pm = powermeter.Powermeter(ispm_model, ispm_serial, unit = 'dBm', wavelength = 2070)
	
		
		metadata = collections.OrderedDict([
				('Configuration', 'MLL - PC - MC(D) doublepass - PC - 90:10 (PD) - CORN05 - PC - MC(A) - MC(B) - PC - Wall FC - 1:2 - SNSPDs'),
				('channels', [5,6]),
				('thresholds (V)', [0.10, 0.10]),
				('biases (V)', [-0.86, -0.86]),
				('integration time (s)', t),
				('histogram window (ns)', hist_window),
				('Single photon wavelength (nm)', 2059),
				('Power coupled (dBm)', pm.measure())
				])
			
		fig.write_to_csv(data, filename = path + r'\histogram.csv', top_labels = ['Delay (ns)', 'Total Coincides'], metadata_kvps = metadata)
		
		
		
# 	for i in range(5):
# 		print ( 'integrating...' )
# 
#  		print ( det.receive_packet() )
		# det.set_delay(channels = [12], delays = [delays[i]])
# 		time.sleep(2)
# 		print (i,':',det.integrate(0.5)['counts'][4:6])
	
	print ('done')
	
	