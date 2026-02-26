
import serial, re, time, math
from collections import deque as fifo
from random import shuffle
from serial.tools import list_ports




class VOA(object):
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

	serial_number = None					# Device serial number (populated on init)
	serial_port = None						# Serial port object
	serial_port_name = None					# Name of serial port, eg 'COM1' or '/dev/tty1'
	baudrate = 9600							# Serial port baud rate (signalling frequency, Hz)
	log = fifo(maxlen = 512)				# Log FIFO of sent commands and received errors
	log_handler = None						# Function which catches log dictionaries
	log_to_stdout = False					# Copy new log entries to stdout
	response_timeout = 5.000				# Timeout for RESPONSE_OK or error to set commands
	inter_response_timeout = 0.020			# Timeout for response or error to get commands
	
	RESPONSE_OK = 'Done\r\n'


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
		if 'serial_port_name' in kwargs:
			# Open serial communication
			# This will throw a serial.serialutil.SerialException if busy
			self.serial_port = serial.Serial(self.serial_port_name, self.baudrate, timeout=self.response_timeout)
			
			# # Store the parsed value
			# if ob is not None:
			# 		self.device_id = ob.groups()[0]
			# else:
			# 	print('Qontroller.__init__: Warning: Unable to determine ID of device on port {0} (received response "{1}").'.format(self.serial_port_name, ":".join("{:02x}".format(ord(c)) for c in response)))
			
		else:
			raise AttributeError('serial_port_name must be specified on VOA initialisation.')
		
		# Set a time benchmark
		self.init_time = time.time()

		# Turn off echo
		# self.transmit('E0\r\n')

		# time.sleep(0.05)
		# self.serial_number = self.issue_command('V2', output_regex = '([0-9-]+)')

	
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

		if type(command_string) == str:
			self.serial_port.write(command_string.encode('utf-8'))
		elif type(command_string) == bytes or type(command_string) == bytearray:
			self.serial_port.write(command_string)
		else:
			raise RuntimeError("command_string type, {:}, must be str or bytes or bytearray".format(type(command_string)))

	
	
	def receive (self, length = 0):
		"""
		Low-level receive data method which also checks for errors.
		"""
		# Ensure serial port is open
		if not self.serial_port.is_open:
			self.serial_port.open()
		
		# Read from port
		lines = []
		
		if length == 0:
			
			# Check if there's anything in the input buffer
			while self.serial_port.in_waiting > 0:
				# Get a line from the receive buffer
				line = self.serial_port.readline().decode('utf-8')
				
				# No error, keep the line
				lines.append(line)
		else:
			lines = b''
			# Check if there's anything in the input buffer
			while self.serial_port.in_waiting > 0:
				# Get a line from the receive buffer
				line = self.serial_port.read()
				# No error, keep the line
				lines = lines + line
		
		return lines
	
	
	def wait (self, seconds=0.0):
		"""
		Do nothing while watching for errors on the serial bus.
		"""
		start_time = time.time()
		while time.time() < start_time + seconds:
			self.receive()
	
	
	def issue_command (self, command_text, n_lines_requested=2**31, output_regex='(.*)'):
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
		lines = self.receive()
		
		
		self.transmit(command_text+'\r\n')
		
		# Receive response
		lines = []
		start_time = time.time()
		last_message_time = start_time
		while (((self.RESPONSE_OK not in lines)								# OK not received
			and (len(lines) < n_lines_requested)							# Not enough data
			and (time.time() - start_time < self.response_timeout))			# Not timed out
				or (time.time() - last_message_time < self.inter_response_timeout)):
				
				# Receive data
				rec_lines = self.receive()
				
				# Update the last time a message was received
				# We won't proceed now until self.inter_response_timeout has elapsed
				if len(rec_lines) > 0:
					last_message_time = time.time()
					
				# Integrate received lines and errors
				lines.extend(rec_lines)
		
		# We timed out.
		if len(lines) == 0:
			# If we are setting something, just warn the user
			print('Warning: VOA.set_command: Response to command {0} timed out after {1} ms.'.format(command_text, 1000*(last_message_time - start_time)))
		
		# Parse the output
		values = []
		for line in lines:
			op = re.match(output_regex, line)
			if op is not None:
				groups = op.groups()
				values.append(groups[0])
			
		if len(values) == 0:
			return None
		elif len(values) == 1:
			return values[0]
		else:
			return values


	def set_attenuation(self, attenuation, units = 'dB'):

		if units == 'dB':
			att = attenuation
		elif units == 'lin' or units == 'linear':
			att = - 10 * math.log(attenuation, 10)

		self.issue_command(command_text = 'A{:.3f}'.format(att))




