# -*- coding: utf-8 -*-
"""
Created on Mon Sep 26 15:27:33 2016

@author: jk5430
"""

from __future__ import print_function, division
import __init__
import visa, time

nA = 1e-6
uA = 1e-6
mA = 1e-3

class Sourcemeter(object):
	
	def __init__(self):
		self.rn = 0
		self.rm = visa.ResourceManager()
		self.inst = 0
		self.buffername = "\"vbuf\""
		self.output = False
		
# 		print (self.rm.list_resources())
		
	def connect(self, resourceName = 'USB0::0x05E6::0x2450::04131844::INSTR'):
		self.rn = resourceName
		self.reset()
	
	def reset(self):
		self.inst = self.rm.open_resource(self.rn)
		self.inst.write("*RST")
		self.inst.write("*LANG SCPI")
		self.inst.write("OUTP 0")
		self.inst.write("TRACe:MAKE " + self.buffername + ", 10000")
		
	def setoutput(self, state):
		'''
		TRUE for on, FALSE for off
		'''
		self.inst.write("OUTP " + str(state*1))
		self.output = state
	
	def setVolt(self, v):
		self.inst.write(":SOUR:FUNC VOLT")
		self.inst.write("SOUR:VOLT " + str(v))
		
	def getVolt(self):
		return float(self.inst.query("MEAS:VOLT? \"vbuf\",READ"))
	
# 	def setVoltRange(self, v):
	
	def getVoltRange(self, v):
		return float(self.inst.write("SOUR:VOLT:RANG?"))
	
	def setVoltRange(self, v):
		self.inst.write("SOUR:VOLT:RANG " + str(v))
	
	def setCurr(self, i):
		self.inst.write(":SOUR:FUNC CURR")
		self.inst.write("SOUR:CURR " + str(i))

	def getCurr(self):
		return float(self.inst.query("MEAS:CURR? \"vbuf\",READ"))
	
	def getCurrLim(self):
		return float(self.inst.write(":SOUR:CURR:ILIM? \"vbuf\",READ"))
	
	def setCurrLim(self, i):
		self.inst.write("SOUR:VOLT:ILIM " + str(i))
	
	def setCurrRange(self, i):
		self.inst.write("SENS:CURR:RANG " + str(i))

	
	
	def shutdown(self):
# 		self.inst.write("*RST")
		self.inst.write("OUTP 0")
		time.sleep(0.1)
		try:
			self.rm.close()
		except:
			print ('Closing connection threw an error!')
	
	
	#===========================================================================
	# Convenience set/get methods: i.e. sm.voltage = 10
	#===========================================================================
	@property
	def voltage_range(self):
		return 
	
	@property
	def voltage(self):
		# get voltage in Volts
		return self.getVolt()
	
	@voltage.setter
	def voltage(self, v):
		# set voltage in Volts
		self.setVolt(v)
		
	@property
	def current(self):
		# get current in Amps
		return self.getCurr()
	
	@current.setter
	def current(self, i):
		# set current in Amps
		self.setCurr(i)
	
	@property
	def current_limit(self):
		return self.getCurrLim()
	
	@current_limit.setter
	def current_limit(self, i):
		if i < 10*nA:
			self.setCurrRange(10*nA)
		elif i < 100*nA:
			self.setCurrRange(100*nA)
		elif i < 1*uA:
			self.setCurrRange(1*uA)
		elif i < 10*uA:
			self.setCurrRange(10*uA)
		elif i < 100*uA:
			self.setCurrRange(100*uA)
		elif i < 1*mA:
			self.setCurrRange(1*mA)
		elif i < 10*mA:
			self.setCurrRange(10*mA)
		elif i < 100*mA:
			self.setCurrRange(100*mA)
		else:
			self.setCurrRange(1)
		
		self.setCurrLim(i)
	
		 
	

if __name__ == '__main__':
#	 print(list_visa_instruments())

	
	# Keithley DMM6500 Address
	
	sm = Sourcemeter()
	sm.connect()
	
# 	print (sm.current_limit)
	sm.current_limit = 1.5*mA
	sm.voltage = 2
	sm.setoutput(True)
	print (sm.current)
	time.sleep(1)
	sm.setoutput(False)
	
	del (sm)
	
	quit()
	
	
	time.sleep(5)
	
# 	print (k2450.getVolt())
# 	print (k2450.getCurr())
	
	sm.setVolt(0.)
	
	sm.setoutput(True)
	sm.setCurrRange(100*uA)
	sm.setCurrLim(30*uA)
	
# 	voltages = [-6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6]
	voltages = [i for i in range(0, 35, 2)]
	import time
	
	for v in voltages:
# 		k2450.setVolt(round(float(v),2))
		V, I = sm.getVolt(),sm.getCurr()/uA
		print('V = {:.3f} V, I = {:.3f} uA, '.format(V, I), end='')
		print('P = {:.3f} uW, R = {:.3f} Mohm'.format(I*V, V/I))
		time.sleep(0.3)
 
# 	k2450.setVolt(0)
# 	print (k2450.getVolt())
# 	print (k2450.getCurr())
	
	time.sleep(4)
	sm.setoutput(False)
	
	try:
# 		k2450.shutdown()
		del(k2450)
		print('del ( k2450 ) successful!')
	except:
		print('An error occurred')