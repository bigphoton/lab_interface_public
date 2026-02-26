

import qontrol_new as qontrol
import time, sys, random
import numpy as np

serial_port_name = "/dev/ttyUSB2"
q = qontrol.MXMotor(serial_port_name = serial_port_name)


sys.stdout.write ("\nQontroller '{:}' initialised with firmware {:} and {:} channels\n".format(q.device_id, q.firmware, q.n_chs) )

sys.stdout.write ("\nWaiting 10s\n")
time.sleep(1.0)

xranges = [ (1400,2600),
			(650, 1300),
			(1200, 2900),
			(0, 2200)]

for ch in range(3):
	q.xmin[ch] = 0
	q.xmax[ch] = xranges[ch][1]

thetas = np.arange(0, 200*np.pi, np.pi/100)

centres = [np.mean(xranges[i]) for i in range(3)]
rs = [(xranges[i][1] - xranges[i][0])/2 for i in range(3)]
vmax = 200
q.vmax[:] = vmax

for theta in thetas:
	print('Theta is {}/{}'.format(theta, thetas[-1]))
# 	if abs(theta) > 1e-3:
# 		q.vmax[1] = float(np.sin(theta)*vmax + 10)
# 		q.vmax[2] = float(np.cos(theta)*vmax + 10)
	q.x[0] = float(centres[0] - rs[0]*np.cos(theta/(5)))
	q.x[1] = float(centres[1] + rs[1]*np.sin(theta))
	q.x[2] = float(centres[2] + rs[2]*np.cos(theta))
	
# 	q.wait_until_stopped()
	time.sleep(0.05)
	
# for i in range(20):
# 	
# 	print ("iteration ",i)
# 	
# 	# Go
# 	for ch,xrange in zip(chs, xranges):
# 		
# 		v = random.uniform(100.0,300.0)
# 		if (v < 200):
# 			q.ustep[ch] = 8
# 		else:
# 			q.ustep[ch] = 7
# 		
# 		q.vmax[ch] = v
# 		q.x[ch] = random.uniform(xrange[0],xrange[1]);
# 
# 	# Wait for motion to stop
# 	time.sleep(0.1)
# 	q.wait_until_stopped()


# Go back
q.ustep[:] = 8
q.vmax[:] = 100.0
q.x[:] = 0;

# Wait for motion to stop
sys.stdout.write ("Waiting for motion to stop...")
sys.stdout.flush()
q.wait_until_stopped()
sys.stdout.write ("stopped.\n")