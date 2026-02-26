'''
Created on 30 Oct 2020

@author: Dominic Sulway
'''

# Script for connecting to Qontrol M2 enabled stepper motors, executing
# trajectories for fibre coupling, and then disconnecting. 

# Script conventions:
# The M2 board has 6 ports indexed from 0. This script is written to opeprate 
# with the convention {'x0':0, 'y0':1, 'z0':2,'x1':3, 'y2':4, 'z3':5} for xyz translational 
# qontrol across two seperate translation stages.
# Values for XMIN, XMAX, VMAX, IMAX, USSTEP and MODE must be entered in here 
# manually after initial calibration depeniding on the translation stage in use

import __init__
import qontrol_new
import time, sys, random
import platform, sys, pyvisa, time
import numpy as np

class MotorTrajectories:

	def __init__(self, port):
		self.port = port
		self.ch_config = {'x0':0, 'y0':1, 'z0':2, 'p':3}
		self.xmin = {'x0':0, 'y0':0, 'z0':0, 'p':0}
		self.xmax = {'x0':800, 'y0':1300, 'z0':1900, 'p':2000}
		self.vmax = {'x0':100, 'y0':100, 'z0':100, 'p':100}
		self.imax = {'x0':1000, 'y0':1000, 'z0':1000, 'p':1000}
		self.mode = {'x0':21, 'y0':31, 'z0':21, 'p':31}
		self.m2 = None
		self.n_chs = None
		print('Firing up motor trajectories...')

	def connect_device(self):
		print('Connecting to {}'.format(self.port))
		self.m2 = qontrol_new.MXMotor(serial_port_name = '/dev/'+self.port)
		self.n_chs = self.m2.n_chs

	def square_hopper(self, stage, hops, ustepy, ustepz, dy, dz):
		self.stage = stage
		self.hops = hops
		self.ustepy = ustepy
		self.ustepz = ustepz
		self.dy = dy
		self.dz = dz

		# if self.stage == 'right':
		# 	y0_id = self.ch_config.pop('y0')
		# 	z0_id = self.ch_config.pop('z0')

		if self.stage == 'left':
			y0_id = self.ch_config.pop('y0')
			y0_min = self.xmin.pop('y0')
			y0_max = self.xmax.pop('y0')
			y0_vmax = self.vmax.pop('y0')
			y0_imax = self.imax.pop('y0')
			y0_mode = self.mode.pop('y0')

			z0_id = self.ch_config.pop('z0')
			z0_min = self.xmin.pop('z0')
			z0_max = self.xmax.pop('z0')
			z0_vmax = self.vmax.pop('z0')
			z0_imax = self.imax.pop('z0')
			z0_mode = self.mode.pop('z0')
			
		if not isinstance(ustepy, int):
			raise TypeError('Ustep y must be an integer')
		if ustepy<0 or ustepy>8:
			raise TypeError('Ustep y must be between 0 and 8')
		else:
			self.m2.ustep[y0_id] = ustepy

		if not isinstance(ustepz, int):
			raise TypeError('Ustep z must be an integer')
		if ustepz<0 or ustepz>8:
			raise TypeError('Ustep z must be between 0 and 8')
		else:
			self.m2.ustep[z0_id] = ustepz


		for _ in range(hops):
			y0 = self.m2.x[y0_id]
			z0 = self.m2.x[z0_id] 
			z1 = z0 - dz
			z2 = z1 + dz
			y1 = y0 + dy

			self.m2.x[z0_id] = z1
			time.sleep(1)
			self.m2.x[z0_id] = z2
			time.sleep(1)
			self.m2.x[y0_id] = y1
			time.sleep(1)

	def disconnect_device(self):
		self.m2.close()
		print('Disconnecting from {}'.format(self.port))


MT = MotorTrajectories('ttyUSB2')
MT.connect_device()
MT.square_hopper('left', 4, 8, 8, 100, 500)
MT.disconnect_device()