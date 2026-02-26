# -*- coding: utf-8 -*-
"""
Created on Mon July 18 15:27:33 2019

Linux support added by DAS 11/02/20. 

This has been deprecated in favor of DMM6500.py. 
Should be removed in due time. AH 05/06/2024

@author: jb12101
"""

from __future__ import print_function, division
import __init__
import pyvisa, time, os

class keithley_6500(object):
	
	def __init__(self):
		self.rn = 0
		self.rm = pyvisa.ResourceManager()
		self.inst = 0
		
	if os.system == 'posix':		
		def connect(self, resourceName = 'USB0::1510::25856::04394796::0::INSTR', timeout_ms = 12000):
			self.rn = resourceName
			self.inst = self.rm.open_resource(self.rn)	
			print ('Device identifies as {:}'.format(self.inst.query('*IDN?')))
			self.inst.timeout = timeout_ms
	else:
		def connect(self, resourceName = 'USB0::0x05E6::0x6500::04394796::INSTR', timeout_ms = 12000):
			self.rn = resourceName
			self.inst = self.rm.open_resource(self.rn)	
			print ('Device identifies as {:}'.format(self.inst.query('*IDN?')))
			self.inst.timeout = timeout_ms

	def measure(self):
		
		self.inst.write(":SENS:VOLT:NPLC 1")  # Number of Power Line Cycles; set to 1 cycle
		self.inst.write(":SENS:VOLT:AZER OFF") # Disable the auto zero
		self.inst.write(":SENS:VOLT:AVER:TCON REP")  # Set averaging to repeating average
		self.inst.write(":SENS:VOLT:AVER:COUN 1")  # Set average filter count of 1
		self.inst.write(":SENS:VOLT:AVER ON")  # Turn on averaging
		
		return float(self.inst.query(":READ?"))
			
			
# 	def __del__(self):
#         
# 		self.inst.clear()
# 		self.inst.close()

if __name__ == '__main__':
 
 	
	k6500 = keithley_6500()
	k6500.connect()
	test = k6500.measure()
	print(test)
 	