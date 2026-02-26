import csv 
import BlueTubeTempReader
import time 
from datetime import datetime 
import numpy as np
import os
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib
from powermeter import Powermeter
from labpy3 import blue_lion as lion




"""
Script that runs in background to monitor cryo temp.
SC 21/05/2021
"""

def record_temp(total_time, 
				time_interval, 
				usb_port='ASRL/dev/ttyUSB4::INSTR', 
				instr_port=6,
				folder=None,
				file_identifier='', 
				pm1=None, 
				pm2=None,
				laser=None,
				laser_intervals=None):

	""" Total_temp = Total time in seconds that you want to monitor the temp for.
		time_interval = how often in seconds you want to record the temp
		plot_interval = how often to update the plot
		record_data= Boolean - Save all the temp data - WARNING:: THIS CAN RESULT IN A VERY LARGE FILE
		usb_port - usb_port of the SRS mainframe
		isntr_port- port within the mainframe that has temp box"""

	no_intervals = int(np.ceil(total_time/time_interval))
	start_time = datetime.now()

	filepath = os.path.join(folder, 'temp_log_' + file_identifier + '_{:}.csv'.format(time.strftime("%Y-%m-%d %H-%M")))

	# Confirm choices
	print("\n Current Time =", start_time.strftime("%H_%M_%S"))
	print("\n Recording temps for " + str(total_time/60) + "mins every " + str(time_interval) + " seconds.")
	print("\n This is " + str(no_intervals) + " data points.")

	# Grab the SRS Mainframe
	tm = BlueTubeTempReader.Tempmeter(usb_port, instr_port)

	column_names = ["Time", 
				 	"T2K",
					"T4K",
					"T40K",
					"V2K",
					"V4K",
					"V40K", 
					"T2K_raw",
					"T4K_raw",
					"T40K_raw",
					"V2K_raw",
					"V4K_raw",
					"V40K_raw", 
					"OpticalPower1",
					"OpticalPower2"]

	# Create dataframe and corresponding csv for data saving, complain if exists
	df = pd.DataFrame(columns=column_names, index=None)

	if os.path.isfile(filepath):
		raise NotImplementedError("Output file already exists, change filename to stop overwriting!")

	df.to_csv(filepath)

	interval_counter = 0

	for i in range(no_intervals):
		time.sleep(time_interval)
		current_time = datetime.now()

		converted_values = tm.measure()
		raw_values = tm.measure_raw()

		df_old = pd.read_csv(filepath)

		if pm1 is not None:
			optical_power_1 = pm1.measure()
		else:
			optical_power_1 = "N/A"

		if pm2 is not None:
			optical_power_2 = pm2.measure()
		else:
			optical_power_2 = "N/A"
		

		if laser_intervals is not None:
			interval_counter += 1
			if interval_counter >= laser_intervals:
				laser_sweep(laser)

		df_new = pd.DataFrame([[current_time, *converted_values, *raw_values, optical_power_1, optical_power_2]], columns=column_names, index=None)
		df = pd.concat([df_old, df_new], ignore_index=True, join="inner")
		df.to_csv(filepath)


def laser_sweep(laser, file_identifier):
	 # Define empty arrays in which to store your data
	sleep_time_lion = 0.2
	wavelengths = np.arange(2010, 2020, 2)  # For testing
	# wavelengths = np.arange(2010, 2085, 2)

	# Scan over the user defined wavelength range and take a power reading
	wavelength_sweep_data = []

	for wl in wavelengths:
		laser.wavelength = wl
		new_wavelength = laser.wavelength
		print('Laser wavelength moved to: ', laser.wavelength, 'nm')
		time.sleep(sleep_time_lion)

		measure_struct = pm_struct.measure()
		print('Raw structure power is: ', measure_struct, 'dBm')

		measure_tap = pm_tap.measure()
		print('Raw tap power is: ', measure_tap, 'dBm')

		new_data = [new_wavelength, measure_struct, measure_tap]
		wavelength_sweep_data.append(new_data)


	df = pd.DataFrame(wavelength_sweep_data, columns=['Wavelength', 'Structure Power', 'Tap Power'])
	df.to_csv(folder + 'laser_data' + file_identifier +  '/laser_sweep_' + file_identifier + '{:}.csv'.format(time.strftime("%Y-%m-%d %H-%M")))
		
	# Reset laser to start wavelength
	laser.wavelength = 2010.0
	print('Laser set back to:', laser.wavelength, 'nm\n')
	print('Data aquisition complete, well done!')


if __name__ == "__main__":

	record_time = 86400*5  	# How long to run for, in seconds, 86400 is 24 hours
	time_interval = 10		# How often to query the temp, in seconds

	# folder=r'/home/mr19164/Dropbox/SWIR/Experiments/Apparatus/Cryotest/blue_tube_temp_readout/'
	folder=r'/home/mr19164/Dropbox/SWIR/Experiments/Apparatus/Cryotest/BT2024/SpliceTest/'

	pm_struct = Powermeter(model="PM100D", unit="dBm", serial="P0028720", wavelength=2000.0, averages=1000)
	pm_tap = Powermeter(model='PM100USB', unit="dBm", serial='P2005655', wavelength = 2000, averages = 1000)                            
    
	laser = lion.LionMotor() 
	laser.wavelength = 2010.0

	# laser_intervals = 180  # Number of time_intervals to wait before sweeping the laser
	laser_intervals = 5  # For testing

	record_temp(record_time, time_interval, folder=folder, file_identifier=('optical_cool_down_splice'), pm1=pm_struct, pm2=pm_tap, laser=laser, laser_intervals=laser_intervals)
