# -*- coding: utf-8 -*-
import serial, re, time
from collections import deque as fifo
from random import shuffle
from serial.tools import list_ports


Q8_ERRORS = {0:'Unknown error.',
	1:'Over-voltage error on channel {ch}.',
	2:'Over-current error on channel {ch}.',
	3:'Power error.',
	10:'Unrecognised command.',
	11:'Unrecognised input parameter.',
	12:'Unrecognised channel, {ch}.',
	13:'Operation forbidden.',
	20:'Powered up.'}




class Qontroller(object):
	"""
	Super class which handles serial communication, device identification, and logging.
	
		device_id = None					Device ID
		serial_port = None					Serial port object
		serial_port_name = None				Name of serial port, eg 'COM1' or '/dev/tty1'
		error_desc_dict = Q8_ERRORS			Error code descriptions
		log = fifo(maxlen = 256)			Log FIFO of sent commands and received errors
		log_handler = None					Function which catches log dictionaries
		log_to_stdout = True				Copy new log entries to stdout
		response_timeout = 0.050			Timeout for response or error to commands
		inter_response_timeout = 0.020		Timeout for response or error to get commands
	"""

	device_id = None						# Device ID (i.e. [device type]-[device number])
	serial_port = None						# Serial port object
	serial_port_name = None					# Name of serial port, eg 'COM1' or '/dev/tty1'
	baudrate = 115200						# Serial port baud rate (signalling frequency, Hz)
	error_desc_dict = Q8_ERRORS				# Error code descriptions
	log = fifo(maxlen = 512)				# Log FIFO of sent commands and received errors
	log_handler = None						# Function which catches log dictionaries
	log_to_stdout = False					# Copy new log entries to stdout
	response_timeout = 0.050				# Timeout for RESPONSE_OK or error to set commands
	inter_response_timeout = 0.020			# Timeout for response or error to get commands
	
	RESPONSE_OK = 'OK\n'
	ERROR_FORMAT = '[A-Za-z]{1,3}(\d+):(\d+)'


	def __init__(self, *args, **kwargs):
		"""
		Initialiser.
		"""
		
		# Get arguments from init
		
		# Populate parameters, if provided
		for para in ['device_id', 'serial_port_name', 'error_desc_dict', 'log_handler', 'log_to_stdout', 'response_timeout', 'inter_response_timeout', 'baudrate']:
			try:
				self.__setattr__(para, kwargs[para])
			except KeyError:
				continue
		
		# Serial port, either directly or via device ID
		if 'device_id' in kwargs:
			# Search for port with matching device ID
			ob = re.match('(Q\w+)-([0-9a-fA-F]+)', self.device_id)
			targ_dev_type,targ_dev_num = ob.groups()
			if ob is None:
				raise AttributeException('Entered device ID ({0}) must be of form "[device type]-[device number]" where [device number] can be hexadecimal'.format(self.device_id))
			
			# Find serial port based on provided device ID
			candidates = []
			possible_ports = list(list_ports.comports())
			shuffle(possible_ports)
			for port in possible_ports:
				try:
					# Define the serial port
					self.serial_port = serial.Serial(port.device, self.baudrate, timeout=self.response_timeout)
					self.serial_port.close()
					self.serial_port.open()
					# Transmit our challenge string
					self.serial_port.write("id?\n".encode('utf-8'))
					# Receive response
					response = self.serial_port.read(size=64)
					try:
						response = response.decode("utf-8") 
					except UnicodeDecodeError:
						print ("Warning: Qontroller.__init__: Unable to decode response '{:}' on port {:}. Proceeding.".format(response, port))
						response = ''
					# Check if we received a response
					if response is not ''.encode('utf-8'):
						# Match the device ID
						ob = re.match('(Q\w+)-([0-9a-fA-F]+)\n', response)
						if ob is not None:
							dev_type,dev_num = ob.groups()
							candidates.append({'dev_type':dev_type, 'dev_num':dev_num, 'port':port.device})
							if dev_type == targ_dev_type and dev_num == targ_dev_num:
								self.serial_port_name = port.device
								break
					
					# Close port
					self.serial_port.close()
					
				except serial.serialutil.SerialException:
					print (' port busy.')
					continue
			
			# If the target device is not found
			if not self.serial_port.is_open:
				# Check whether we found another possibility
				for candidate in candidates:
					if candidate['dev_type'] == targ_dev_type:
						self.device_id = candidate['dev_type']+'-'+candidate['dev_num']
						self.serial_port_name = candidate['port']
						print ('Qontroller.__init__: Warning: Specified device ID ({0}) could not be found. Using device with matching type ({2}) on port {1}.'.format(kwargs['device_id'], self.serial_port_name, self.device_id))
						break
				# If no similar device exists, abort
				if all([candidate['dev_type'] != targ_dev_type for candidate in candidates]):
					raise AttributeError('Specified device ID ({0}) could not be found.'.format(kwargs['device_id']))
			
			print ('Using serial port {0}'.format(self.serial_port_name))
			# If serial_port_name was also specified, check that it matches the one we found.
			if ('serial_port_name' in kwargs) and (self.serial_port_name != kwargs['serial_port_name']):
				print ('Qontroller.__init__: Warning: Specified serial port ({0}) does not match the one found based on the specified device ID ({1}, {2}). Using serial port {2}.'.format(kwargs['serial_port_name'], self.device_id, self.serial_port_name))
			
		elif 'serial_port_name' in kwargs:
			# Open serial communication
			# This will throw a serial.serialutil.SerialException if busy
			self.serial_port = serial.Serial(self.serial_port_name, self.baudrate, timeout=self.response_timeout)
			
			# Get device ID
			# Transmit our challenge string
			# This repeated try mechanism accounts for serial ports with starting hiccups
			for t in range(10):
				# Clear buffer
				self.serial_port.reset_input_buffer()
				self.serial_port.reset_output_buffer()
				self.serial_port.write('id?\n'.encode('utf-8'))
				# Receive response
				start_time = time.time()
				# Wait for first byte to arrive
				while (self.serial_port.in_waiting == 0) and (time.time() - start_time < 0.2):
					pass
				# Allow time for subsequent bytes
				time.sleep(0.05)

				# Read response
				response = self.serial_port.read(size=64)
				# decode response if bytes
				try:
					response = response.decode('utf-8') if isinstance(response, bytes) else response
				except:
					print ('Warning: Response could not be decoded - check the baudrate of the device.')
					response = ''

				# Parse it
				try:
					ob = re.match('(Q\w+-[0-9a-fA-F]+)\n', response)
				except TypeError:
					ob = re.match('(Q\w+-[0-9a-fA-F]+)\n', response.decode())
				# Check whether it's valid
				if ob is not None:
					break
			
			# Store the parsed value
			if ob is not None:
					self.device_id = ob.groups()[0]
			else:
				print('Qontroller.__init__: Warning: Unable to determine ID of device on port {0} (received response "{1}").'.format(self.serial_port_name, ":".join("{:02x}".format(ord(c)) for c in response)))
			
		else:
			raise AttributeError('At least one of serial_port_name or device_id must be specified on Qontroller initialisation.')
		
		# Set a time benchmark
		self.init_time = time.time()
	

	def close(self):
		"""
		Destructor.
		"""
		
		# Close serial port
		if self.serial_port is not None and self.serial_port.is_open:
			self.serial_port.close()

	
	def __del__(self):
		self.close()
	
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
			
			# Check if it's an error by parsing it
			err = self.parse_error(line)
			if err is None:
				# No error, keep the line
				lines.append(line)
			else:
				# Line represents an error, add to list
				errs.append(err)
		
		# Add any errors we found to our log
		for err in errs:
			self.log_append(type='err', id=err['id'], ch=err['ch'], desc=err['desc'])
		
		return (lines, errs)
	
	
	def log_append (self, type='err', id='', ch=0, value=0, desc=''):
		"""
		Append an event to the log, adding both a calendar- and a process-timestamp."
		"""
		# Append to log fifo
		self.log.append({'timestamp':time.asctime(), 'proctime':time.time()-self.init_time, 'type':type, 'id':id, 'ch':ch, 'value':value, 'desc':desc})
		# Send to handler function (if defined)
		if self.log_handler is not None:
			self.log_handler(self.log[-1])
		# Send to stdout (if requested)
		if self.log_to_stdout:
			self.print_log (n = 1)
	
	
	def print_log (self, n = None):
		"""
		Print the n last log entries. If n == None, print all log entries.
		"""
		if n is None:
			n = len(self.log)
		
		for i in range(-n,0):
			print('@ {0: 8.1f} ms, {1} : {2}'.format(1000*self.log[i]['proctime'], self.log[i]['type'], self.log[i]['desc']) )
	
	
	def parse_error (self, error_str):
		"""
		Parse an encoded error (e.g. E02:07) into its code, channel, and human-readable description.
		"""
		# Regex out the error and channel indices from the string
		ob = re.match(self.ERROR_FORMAT, error_str)
		
		# If error_str doesn't match an error, return None
		if ob is None:
			return None
		
		# Extract the two matched groups (i.e. the error and channel indices)
		errno,chno = ob.groups()
		errno = int(errno)
		chno = int(chno)
		
		# Get the error description; if none is defined, mark as unrecognised
		errdesc = self.error_desc_dict.get(errno, 'Unrecognised error code.').format(ch=chno)
		
		return {'type':'err', 'id':errno, 'ch':chno, 'desc':errdesc}
	
	
	def wait (self, seconds=0.0):
		"""
		Do nothing while watching for errors on the serial bus.
		"""
		start_time = time.time()
		while time.time() < start_time + seconds:
			self.receive()
	
	
	def issue_command (self, command_id, ch=None, operator='', value=None, n_lines_requested=2**31, target_errors=None, output_regex='(.*)'):
		"""
		Transmit command ([command_id][ch][operator][value]) to device, wait for response.
		
			command_id			Command header (e.g. 'v' in 'v7=1.0')
			ch				Channel index to apply command to (e.g. '7' in 'v7=1.0')
			operator			Type of command in {?, =} (e.g. '=' in 'v7=1.0')
			value				Value of set command (e.g. '1.0' in 'v7=1.0')
			n_lines_requested	Lines of data (not error) to stop after receiving
			target_errors		Error numbers which will cause us to return
		"""
		# Check for previous errors
		lines,errs = self.receive()
		
		# Transmit command
		if ch is None:
			ch = ''
		if value is None:
			value = ''
		tx_str = '{0}{1}{2}{3}'.format(command_id, ch, operator, value)
		self.transmit(tx_str+'\n')
		
		# Log it
		self.log_append(type= 'set' if operator is '=' else 'get', id=command_id, ch=ch, desc='Command: '+tx_str+'.')
		
		# Receive response
		lines = []
		errs = []
		if target_errors is None:
			target_errors = []
		start_time = time.time()
		last_message_time = start_time
		while (((self.RESPONSE_OK not in lines)								# OK not received
			and (len(lines) < n_lines_requested)							# Not enough data
			and all([err['id'] not in target_errors for err in errs])		# No relevant errors
			and (time.time() - start_time < self.response_timeout))			# Not timed out
				or (time.time() - last_message_time < self.inter_response_timeout)):
				
				# Receive data
				rec_lines,rec_errs = self.receive()
				
				# Update the last time a message was received
				# We won't proceed now until self.inter_response_timeout has elapsed
				if len(rec_lines) + len(rec_errs) > 0:
					last_message_time = time.time()
					
				# Integrate received lines and errors
				lines.extend(rec_lines)
				errs.extend(rec_errs)
				
				# Check whether we have received a fatal error
				if any([err['id'] in target_errors for err in errs]):
					raise RuntimeError('Received targetted error code {0}, "{1}".'.format(err['id'], err['desc']))
		
		# We timed out.
		if len(lines) == 0 and len(errs) == 0:
			if operator == '?':
				# If we are looking for a return value, raise an error
				raise RuntimeError ('Response to command {0} timed out after {1} ms.'.format(tx_str, 1000*(last_message_time - start_time)))
			else:
				# If we are setting something, just warn the user
				print('Qontroller.set_command: Warning: Response to command {0} timed out after {1} ms.'.format(tx_str, 1000*(last_message_time - start_time)))
		
		# Parse the output
		values = []
		for line in lines:
			op = re.match(output_regex, line)
			if op is None:
				value = []
			else:
				value = op.groups()
			values.append(value)
		
		return values



class ChannelVector(object):
	"""
	Custom list class which has a fixed length but mutable (typed) elements, and which phones home when its elements are read or modified.
	"""
	
	set_handle = None
	get_handle = None
	valid_types = (int,float)
	
	def __init__(self, base_list):
		self.list = base_list

	
	def __len__(self):
		return len(self.list)
		
	
	def __getitem__(self, key):
		if isinstance(key, slice):
			# Handle slice key
			return [self[k] for k in range(len(self))[key.start:key.stop:key.step]]
		else:
			# Handle normal key
			if self.get_handle is not None:
				get_val = self.get_handle (key, self.list[key])
				if get_val is not None:
					self.list[key] = get_val
			return self.list[key]
		
	
	def __setitem__(self, key, value):
		if all([type(value) != valid_type for valid_type in self.valid_types]):
			raise TypeError('Attempt to set value to type {0} is forbidden. Valid types are {1}.'.format(type(value), self.valid_types))
		if isinstance(key, slice):
			# Handle slice key
			for k in range(len(self))[key.start:key.stop:key.step]:
				self[k] = value
		else:
			# Handle normal key
			if self.set_handle is not None:
				self.set_handle (key, value)
			self.list[key] = value
		
	
	def __iter__(self):
		return iter(self.list)
	
	
	def __repr__(self):
		return repr([self[i] for i in range(len(self))])


class QXOutput(Qontroller):

	n_chs = 0
	v_full = 0
	v = None		# Channel voltages (direct access)
	i = None		# Channel currents (direct access)
	p = None		# Channel powers (direct access)
	vmax = None		# Channel voltages (direct access)
	imax = None		# Channel currents (direct access)


	def __init__(self, *args, **kwargs):
		#super(type(self), self).__init__(*args, **kwargs)
		super(QXOutput, self).__init__(*args, **kwargs)
		
		# Get our full-scale voltage (VFULL)
		try:
			self.v_full = self.issue_command('vfull', operator = '?', output_regex='([\d\.]+) V')[0][0]
		except:
			print ("QXOutput: Warning: Unable to determine VFULL; using default value 20 V.")
			self.v_full = 20.0
		
		# Get our number of channels
		try:
			self.n_chs = int(self.issue_command('nchan', operator = '?', target_errors = [10], output_regex = '(\d+)\n')[0][0])
		except:
			self.n_chs = kwargs['n_chs']
		
		
		# Set up output direct access
		# These initialise themselves when they are first used (i.e. the 0 init is OK)
		
		# Voltage
		self.v = ChannelVector([0] * self.n_chs)
		self.v.set_handle = lambda ch,val: self.set_value(ch,'v',val)
		self.v.get_handle = lambda ch,val: self.get_value(ch,'v')
		
		self.vmax = ChannelVector([0] * self.n_chs)
		self.vmax.set_handle = lambda ch,val: self.set_value(ch,'vmax',val)
		self.vmax.get_handle = lambda ch,val: self.get_value(ch,'vmax')
		
		# Current
		self.i = ChannelVector([0] * self.n_chs)
		self.i.set_handle = lambda ch,val: self.set_value(ch,'i',val)
		self.i.get_handle = lambda ch,val: self.get_value(ch,'i')
		
		self.imax = ChannelVector([0] * self.n_chs)
		self.imax.set_handle = lambda ch,val: self.set_value(ch,'imax',val)
		self.imax.get_handle = lambda ch,val: self.get_value(ch,'imax')
		
		# Power
		self.p = ChannelVector([0] * self.n_chs)
		self.p.set_handle = lambda ch,val: self.set_value(ch,'p',val)
		self.p.get_handle = lambda ch,val: self.get_value(ch,'p')
	
	
	def set_value (self, ch, para='v', new=0):
		self.issue_command(para, ch=ch, operator='=', value=new)
	
	def get_value (self, ch, para='v'):
		return float(self.issue_command(para, ch = ch, operator = '?', output_regex = '([\d\.]+)')[0][0])
	
	def __setattr__(self, attr, val):
		"""
		FIXME: override to prevent overwriting v i p
		"""
		super(QXOutput, self).__setattr__(attr, val)

