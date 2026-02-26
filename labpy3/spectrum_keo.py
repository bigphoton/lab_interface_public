import __init__
import lion
import pyvisa
import powermeter
from numpy import std, array, arange
import matplotlib.pyplot as plt
import csv


# Print wavelength from lion
#def measure_spectrum_power():

print('Available instruments ...')
rm = pyvisa.ResourceManager()
serial_names=rm.list_resources()
print(serial_names)

pm = powermeter.Powermeter(model = 'PM100D', unit = 'dBm', serial = 'P0011491', wavelength = '2050')

# Define the laser
laser = lion.LionMotor()

# Define the limits of our sweep and step size
wl1 = 2030 #nm
wl2 = 2050 #nm
wl_step = 1 # nm

def measure_spectrum(wl1,wl2,wl_step):

	laser.move_to_wavelength(wl1)
	wls = []
	ps = []

	lx = arange(wl1,wl2,wl_step)
	for x in lx:
		
		laser.move_to_wavelength(x)
		wl = laser.wavelength
		wls.append(wl)
		print ('The Lion wavelength is {} nm'.format(laser.wavelength))
		power = pm.measure()
		ps.append(power)
		print('The powermeter measures {} dBm'.format(power))
	return wls, ps



# Perform measurement
wls, ps = measure_spectrum(wl1, wl2, wl_step) 

powerindex = ps.index(max(ps))
peakwl = wls[powerindex]

# Save the data
'''
with open('SpectrumSM2MZMFull.csv', 'w') as f:
	writer = csv.writer(f)
	writer.writerows(zip(ps,wls))

# Plot spectrum
plt.plot(wls,ps,'r.')
plt.axvline(x = wls[powerindex], label = 'Max. transmission at {} nm'.format(round(peakwl,3)), color = 'k', linestyle = '--')
plt.xlabel('Wavelength (nm)')
plt.xlim((wl1,wl2))
plt.ylabel('Power (dBm)')
plt.title('Power against wavelength for SM2 MZM')
plt.legend(loc='upper left')
plt.show()
plt.savefig(r'/home/bs17411/Pictures/SpectrumSM2MZM.png', dpi = 1000)
'''

print('All done!')