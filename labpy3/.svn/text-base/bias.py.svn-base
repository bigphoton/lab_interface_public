#! /bin/python


import serial
import time
import sys

srl0 = "COM10"
# srl0 = "/dev/ttyUSB0"
# srl1 = "/dev/ttyUSB1"
baud = 9600
timeout = 0.05
n_ports = 4

"""
Syntax:

bias.py {port num} {-s {new voltage}}

Examples:

to read port 3 voltage:

	bias.py 3

to read back all port voltages:

	bias.py

to set port 3 voltage to 1.25 V:

	bias.py 3 -s 1.25

to set all voltages to 1.25 V:

	bias.py -s 1.25

"""

# Check if the set flag (-s) is present
setting = ("-s" in sys.argv)
if setting:
	try:
		vset = float(sys.argv[-1])
	except ValueError:
		setting = False

# Get target port from command line arguments
if len(sys.argv) > 1:
	try:
		targ_port = int(sys.argv[1])
	except ValueError:
		targ_port = None
else:
    targ_port = None

sps = [serial.Serial(srl, baud, timeout=timeout) for srl in [srl0]]

# Refresh our serial ports
for sp in sps:
    sp.close()
    sp.open()


# Port-targetting serial commands
def send (string, port):
    sp = sps[0 if port <= 8 else 1]
    sp.write('SNDT {:},"{:}"\n'.format((port-1)%8 + 1, string).encode('utf-8'))

def flsh (port):
	"""Flush port serial buffers"""
	sp = sps[0 if port <= 8 else 1]
	sp.write('FLSH {:}\n'.format((port-1)%8 + 1).encode('utf-8'))
    
def recv (port, nbytes = 10):
    sp = sps[0 if port <= 8 else 1]
    sp.write('GETN?  {:},{:}\n'.format((port-1)%8 + 1, nbytes).encode('utf-8'))
    time.sleep(0.01)
    try:
        out = sp.read(100)
    except:
        out = 'nil'
    return out


# If no port was specified, unlatch all ports
if targ_port == None:
    ports_to_unlatch = range(1,n_ports+1)
else:
    ports_to_unlatch = [targ_port]



# Get port bias voltages

for port in ports_to_unlatch:
	# Flush port buffers to avoid spurious previous commands
	flsh(port)
	
	# Set or get bias, as requested
	if setting:
		# Set port voltage
		send("VOLT {:}".format(vset), port)
		time.sleep(0.05)
		# Read back the port voltage next
	
	# Ask for port voltage
	send("VOLT?", port)
	resp = recv(port, 20)
	
	# If we cant figure out what the port responded with, assume its off
	try:
		v = float(resp[5:9])
	except:
		v = 0.0
	
	print(v)


# Close our serial ports
for sp in sps:
    sp.close()

