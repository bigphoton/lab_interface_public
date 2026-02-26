# -*- coding: utf-8 -*-
'''
Created on 13 Feb 2020
	
@author: lr15868
'''

import __init__
import sys, pyvisa, time
from PyQt5.QtWidgets import (QApplication, QLabel, QWidget, QPushButton, QVBoxLayout,\
							QComboBox, QMainWindow, QHBoxLayout, QGroupBox, QGridLayout, QTextEdit)
from PyQt5.QtCore import QTimer, QRect
from PyQt5.QtGui import QFont
from labpy3 import thorlabs_mdt


class Window(QMainWindow):
	'''
	This is a PyQT5 GUI interface for controlling the Sacher Lion and
	displaying the current wavelength on the screen
	'''
	
	# Timeout in ms
	TIMEOUT = 100
	MIN_VOLTAGE = 0
	MAX_VOLTAGE = 75
	
	
	def __init__(self):
		super(Window, self).__init__()
		self.mdt = None
		self.port = None
		
		self.initUI()
		
		
	def initUI(self):
		'''Set GUI interface parameters'''
		self.setGeometry(50, 50, 600, 250)
		self.setWindowTitle("Thorlabs MDT Interface")
		self.layout()
		
		# Initialise the app
		windowLayout = QVBoxLayout()
		windowLayout.addWidget(self.group_box) 
		self.setCentralWidget(QWidget(self))
		self.centralWidget().setLayout(windowLayout)
	
		
	def list_resources(self):
		'''List the available resources and generate a GUI list'''
		# Load our list of resources
		available_ports = QComboBox()
		available_ports.setGeometry(QRect(0, 0, 200, 10))
		for i in range(30):
			available_ports.addItem('/dev/ttyUSB{:}'.format(i))
		
		self.ports = available_ports
		return self.ports
	
	
	def layout(self):
		'''Create all of the different widgets for the layout'''
		self.group_box = QGroupBox()
		
		grid = QGridLayout()
		grid.setColumnStretch(1, 4)
		grid.setColumnStretch(2, 4)
		grid.setColumnStretch(3, 4)
		
		# Create connect and disconnect buttons
		self.connect = QPushButton("Connect")
		self.connect.setDefault(False)
		self.connect.clicked.connect(self.connect_state)
		
		self.disconnect = QPushButton("Disconnect")
		self.disconnect.setDefault(False)
		self.disconnect.clicked.connect(self.disconnect_state)
		
		
		
		font = QFont()
		font.setPointSize(14)
		font.setBold(True)
		font.setWeight(75)
		
		self.xlab = QLabel('X')
		self.xlab.setGeometry(QRect(0, 0, 100, 10))
		self.xlab.setFixedHeight(35)
		self.xlab.setFont(font)
		
		self.ylab = QLabel('Y')
		self.ylab.setGeometry(QRect(0, 0, 100, 10))
		self.ylab.setFixedHeight(35)
		self.ylab.setFont(font)
		
		self.zlab = QLabel('Z')
		self.zlab.setGeometry(QRect(0, 0, 100, 10))
		self.zlab.setFixedHeight(35)
		self.zlab.setFont(font)
		
		
		# The voltage setters
		self.voltage_x = QTextEdit('0')
		self.voltage_x.setGeometry(QRect(0, 0, 100, 10))
		self.voltage_x.setFixedHeight(35)
		self.voltage_x.setFixedWidth(100)
		self.voltage_x.setFont(font)
		
		self.voltage_y = QTextEdit('0')
		self.voltage_y.setGeometry(QRect(0, 0, 100, 10))
		self.voltage_y.setFixedHeight(35)
		self.voltage_y.setFixedWidth(100)
		self.voltage_y.setFont(font)
		
		self.voltage_z = QTextEdit('0')
		self.voltage_z.setGeometry(QRect(0, 0, 100, 10))
		self.voltage_z.setFixedHeight(35)
		self.voltage_z.setFixedWidth(100)

		self.voltage_z.setFont(font)
		
		self.set_voltages = QPushButton("Set voltages (V)")
		self.set_voltages.setDefault(False)
		self.set_voltages.clicked.connect(self.update_voltages)
		
		
		'''TODO: Generate the nudge buttons with setattr pythonically'''
		# X NUDGE
		
		# Nudge voltage ± 0.1 V		
		self.nudge_plus_0p1Vx = QPushButton("+0.1 V")
		self.nudge_plus_0p1Vx.setDefault(False)
		self.nudge_plus_0p1Vx.clicked.connect(self.plus0p1x)
		
		self.nudge_minus_0p1Vx = QPushButton("-0.1 V")
		self.nudge_minus_0p1Vx.setDefault(False)
		self.nudge_minus_0p1Vx.clicked.connect(self.minus0p1x)
		
		# Nudge voltage ± 1 V
		self.nudge_plus_1Vx = QPushButton("+1 V")
		self.nudge_plus_1Vx.setDefault(False)
		self.nudge_plus_1Vx.clicked.connect(self.plus1x)
		
		self.nudge_minus_1Vx = QPushButton("-1 V")
		self.nudge_minus_1Vx.setDefault(False)
		self.nudge_minus_1Vx.clicked.connect(self.minus1x)
		
		# Nudge voltage ± 5 V
		self.nudge_plus_5Vx = QPushButton("+5 V")
		self.nudge_plus_5Vx.setDefault(False)
		self.nudge_plus_5Vx.clicked.connect(self.plus5x)
		
		self.nudge_minus_5Vx = QPushButton("-5 V")
		self.nudge_minus_5Vx.setDefault(False)
		self.nudge_minus_5Vx.clicked.connect(self.minus5x)
		
		# Nudge voltage ± 10 V
		self.nudge_plus_10Vx = QPushButton("+10 V")
		self.nudge_plus_10Vx.setDefault(False)
		self.nudge_plus_10Vx.clicked.connect(self.plus10x)
		
		self.nudge_minus_10Vx = QPushButton("-10 V")
		self.nudge_minus_10Vx.setDefault(False)
		self.nudge_minus_10Vx.clicked.connect(self.minus10x)
		
		
		# Y Nudge
		self.nudge_plus_0p1Vy = QPushButton("+0.1 V")
		self.nudge_plus_0p1Vy.setDefault(False)
		self.nudge_plus_0p1Vy.clicked.connect(self.plus0p1y)
		
		self.nudge_minus_0p1Vy = QPushButton("-0.1 V")
		self.nudge_minus_0p1Vy.setDefault(False)
		self.nudge_minus_0p1Vy.clicked.connect(self.minus0p1y)
		
		# Nudge voltage ± 1 V
		self.nudge_plus_1Vy = QPushButton("+1 V")
		self.nudge_plus_1Vy.setDefault(False)
		self.nudge_plus_1Vy.clicked.connect(self.plus1y)
		
		self.nudge_minus_1Vy = QPushButton("-1 V")
		self.nudge_minus_1Vy.setDefault(False)
		self.nudge_minus_1Vy.clicked.connect(self.minus1y)
		
		# Nudge voltage ± 5 V
		self.nudge_plus_5Vy = QPushButton("+5 V")
		self.nudge_plus_5Vy.setDefault(False)
		self.nudge_plus_5Vy.clicked.connect(self.plus5y)
		
		self.nudge_minus_5Vy = QPushButton("-5 V")
		self.nudge_minus_5Vy.setDefault(False)
		self.nudge_minus_5Vy.clicked.connect(self.minus5y)
		
		# Nudge voltage ± 10 V
		self.nudge_plus_10Vy = QPushButton("+10 V")
		self.nudge_plus_10Vy.setDefault(False)
		self.nudge_plus_10Vy.clicked.connect(self.plus10y)
		
		self.nudge_minus_10Vy = QPushButton("-10 V")
		self.nudge_minus_10Vy.setDefault(False)
		self.nudge_minus_10Vy.clicked.connect(self.minus10y)
		
		
		# Z Nudge
		self.nudge_plus_0p1Vz = QPushButton("+0.1 V")
		self.nudge_plus_0p1Vz.setDefault(False)
		self.nudge_plus_0p1Vz.clicked.connect(self.plus0p1z)
		
		self.nudge_minus_0p1Vz = QPushButton("-0.1 V")
		self.nudge_minus_0p1Vz.setDefault(False)
		self.nudge_minus_0p1Vz.clicked.connect(self.minus0p1z)
		
		# Nudge voltage ± 1 V
		self.nudge_plus_1Vz = QPushButton("+1 V")
		self.nudge_plus_1Vz.setDefault(False)
		self.nudge_plus_1Vz.clicked.connect(self.plus1z)
		
		self.nudge_minus_1Vz = QPushButton("-1 V")
		self.nudge_minus_1Vz.setDefault(False)
		self.nudge_minus_1Vz.clicked.connect(self.minus1z)
		
		# Nudge voltage ± 5 V
		self.nudge_plus_5Vz = QPushButton("+5 V")
		self.nudge_plus_5Vz.setDefault(False)
		self.nudge_plus_5Vz.clicked.connect(self.plus5z)
		
		self.nudge_minus_5Vz = QPushButton("-5 V")
		self.nudge_minus_5Vz.setDefault(False)
		self.nudge_minus_5Vz.clicked.connect(self.minus5z)
		
		# Nudge voltage ± 10 V
		self.nudge_plus_10Vz = QPushButton("+10 V")
		self.nudge_plus_10Vz.setDefault(False)
		self.nudge_plus_10Vz.clicked.connect(self.plus10z)
		
		self.nudge_minus_10Vz = QPushButton("-10 V")
		self.nudge_minus_10Vz.setDefault(False)
		self.nudge_minus_10Vz.clicked.connect(self.minus10z)
		
		
		# add our widgets
		grid.addWidget(self.list_resources(),0,0)
		grid.addWidget(self.connect,1,0)
		grid.addWidget(self.disconnect,2,0)
		
		grid.addWidget(self.xlab, 1, 1)
		grid.addWidget(self.ylab, 1, 3)
		grid.addWidget(self.zlab, 1, 5)
		
		# Dialogue entry boxes to put voltages
		grid.addWidget(self.voltage_x,2,1)
		grid.addWidget(self.voltage_y,2,3)
		grid.addWidget(self.voltage_z,2,5)
		grid.addWidget(self.set_voltages,2,6)
		
		'''Nudge buttons'''
		# X
		grid.addWidget(self.nudge_minus_0p1Vx,3,1)
		grid.addWidget(self.nudge_plus_0p1Vx,3,2)
		grid.addWidget(self.nudge_minus_1Vx,4,1)
		grid.addWidget(self.nudge_plus_1Vx,4,2)
		grid.addWidget(self.nudge_minus_5Vx,5,1)
		grid.addWidget(self.nudge_plus_5Vx,5,2)
		grid.addWidget(self.nudge_minus_10Vx,6,1)
		grid.addWidget(self.nudge_plus_10Vx,6,2)
		
		# Y
		grid.addWidget(self.nudge_minus_0p1Vy,3,3)
		grid.addWidget(self.nudge_plus_0p1Vy,3,4)
		grid.addWidget(self.nudge_minus_1Vy,4,3)
		grid.addWidget(self.nudge_plus_1Vy,4,4)
		grid.addWidget(self.nudge_minus_5Vy,5,3)
		grid.addWidget(self.nudge_plus_5Vy,5,4)
		grid.addWidget(self.nudge_minus_10Vy,6,3)
		grid.addWidget(self.nudge_plus_10Vy,6,4)
		
		# Z
		grid.addWidget(self.nudge_minus_0p1Vz,3,5)
		grid.addWidget(self.nudge_plus_0p1Vz,3,6)
		grid.addWidget(self.nudge_minus_1Vz,4,5)
		grid.addWidget(self.nudge_plus_1Vz,4,6)
		grid.addWidget(self.nudge_minus_5Vz,5,5)
		grid.addWidget(self.nudge_plus_5Vz,5,6)
		grid.addWidget(self.nudge_minus_10Vz,6,5)
		grid.addWidget(self.nudge_plus_10Vz,6,6)
		
		self.group_box.setLayout(grid)

		
	def connect_state(self):
		'''Apply the connection to powermeter if button is clicked'''
		if self.connect.isChecked():
			print ('Connect pressed!')
		else:
			if self.mdt is None:
				try:
					self.port = self.ports.currentText()
					print ('Connecting to Thorlabs MDT on:', self.port)
					self.mdt = thorlabs_mdt.PiezoController(port=self.port, MAX_VOLTAGE = self.MAX_VOLTAGE)
					self._is_connected = True
					self.get_voltage_x()
					self.get_voltage_y()
					self.get_voltage_z()
				except:
					print ('Connection failed')
					raise
			
	
	def disconnect_state(self):
		'''Close the connection to powermeter if button is clicked'''
		if self.disconnect.isChecked():
			print ('Disconnect pressed!')
		else:
			print ('Disconnecting from:', self.port)
			self._is_connected = False
			
			if self.mdt is not None:
				self.mdt.__del__()
				self.mdt = None
				self.port = None
				self.voltage_x.setText('-')
				self.voltage_y.setText('-')
				self.voltage_z.setText('-')
				
				print ('OK')
			
	def update_voltages(self):
		'''
		Modify the voltages of the Thorlabs MDT box
		 >> Now redundant due to slow speed for updating all 3 channels
		
		'''
		if self.mdt is not None:
			print ('updating')
			try:
				Vx = float(self.voltage_x.toPlainText())
				Vy = float(self.voltage_y.toPlainText())
				Vz = float(self.voltage_z.toPlainText())
				
				axes = ['x','y','z']
				voltages = [Vx, Vy, Vz]
				inputs = [self.voltage_x, self.voltage_y, self.voltage_z]
				
				for axis, V, dialogue in zip(*[axes, voltages, inputs]):
					
					if self.MIN_VOLTAGE < V < self.MAX_VOLTAGE:
						print ('moving ', axis,' to ', V, 'V')
						self.mdt.set_voltage(axis, V)
						print ('done.')
						dialogue.setText('{:4.1f}'.format(V))
						print ('Voltage set to : {:} V'.format(V))
			except:
				print ('something went wrong')
				
				
	def update_voltage_x(self):
		'''Modify the voltages of the Thorlabs MDT box'''
		if self.mdt is not None:
			print ('updating')
			try:
				axis = 'x'
				V = float(self.voltage_x.toPlainText())
				if self.MIN_VOLTAGE < V < self.MAX_VOLTAGE:
					print ('moving ', axis,' to ', V, 'V')
					self.mdt.set_voltage(axis, V)
					print ('done.')
					self.voltage_x.setText('{:4.1f}'.format(V))
					print ('Voltage set to : {:} V'.format(V))
			except:
				print ('something went wrong')

	def update_voltage_y(self):
		'''Modify the voltages of the Thorlabs MDT box'''
		if self.mdt is not None:
			print ('updating')
			try:
				axis = 'y'
				V = float(self.voltage_y.toPlainText())
				if self.MIN_VOLTAGE < V < self.MAX_VOLTAGE:
					print ('moving ', axis,' to ', V, 'V')
					self.mdt.set_voltage(axis, V)
					print ('done.')
					self.voltage_y.setText('{:4.1f}'.format(V))
					print ('Voltage set to : {:} V'.format(V))
			except:
				print ('something went wrong')
				
	def update_voltage_z(self):
		'''Modify the voltages of the Thorlabs MDT box'''
		if self.mdt is not None:
			print ('updating')
			try:
				axis = 'z'
				V = float(self.voltage_z.toPlainText())
				if self.MIN_VOLTAGE < V < 75 : # HARD CODE THE Z AXIS TO 75 self.MAX_VOLTAGE:
					print ('moving ', axis,' to ', V, 'V')
					self.mdt.set_voltage(axis, V)
					print ('done.')
					self.voltage_z.setText('{:4.1f}'.format(V))
					print ('Voltage set to : {:} V'.format(V))
			except:
				print ('something went wrong')
	
	def get_voltage_x(self):
		'''Get the current voltage of X axis'''
		try:
			V = self.mdt.x
			print ('Voltage X at : {:} V'.format(V))
			self.voltage_x.setText('{:3.1f}'.format(V))
		except:
			pass

	def get_voltage_y(self):
		'''Get the current voltage of the Y axis'''
		try:
			V = self.mdt.y
			print ('Voltage X at : {:} V'.format(V))
			self.voltage_y.setText('{:3.1f}'.format(V))
		except:
			pass
		
	def get_voltage_z(self):
		'''Get the current voltage of the Z axis'''
		try:
			V = self.mdt.z
			print ('Voltage X at : {:} V'.format(V))
			self.voltage_z.setText('{:3.1f}'.format(V))
		except:
			pass
	
	def nudge_voltage(self, axis, V_delta):
		'''nudge the wavelength by the wl_delta amount'''
		if axis == 'x': 
			V = float(self.voltage_x.toPlainText()) + V_delta
			if self.MIN_VOLTAGE < V < self.MAX_VOLTAGE:
				self.voltage_x.setText('{:3.1f}'.format(V))
				self.update_voltage_x()
		elif axis == 'y': 
			V = float(self.voltage_y.toPlainText()) + V_delta
			if self.MIN_VOLTAGE < V < self.MAX_VOLTAGE:
				self.voltage_y.setText('{:3.1f}'.format(V))
				self.update_voltage_y()
		elif axis == 'z': 
			V = float(self.voltage_z.toPlainText()) + V_delta
			if self.MIN_VOLTAGE < V < self.MAX_VOLTAGE:
				self.voltage_z.setText('{:3.1f}'.format(V))
				self.update_voltage_z()
		else:
			print ('Axis ', axis, ' not recognised.')
			
	'''
	X NUDGE BUTTONS
	'''
	def plus0p1x(self):
		'''Increase by 0.1 V'''
		self.nudge_voltage('x', +0.1)
	
	def plus1x(self):
		'''Increase by 1 V'''
		self.nudge_voltage('x', +1)
		
	def plus5x(self):
		'''Increase by 5 V'''
		self.nudge_voltage('x', +5)
	
	def plus10x(self):
		'''Increase by 5 V'''
		self.nudge_voltage('x', +10)
		
	def minus0p1x(self):
		'''Decrease by 0.1 V'''
		self.nudge_voltage('x', -0.1)
	
	def minus1x(self):
		'''Decrease by 1 V'''
		self.nudge_voltage('x', -1)
		
	def minus5x(self):
		'''Decrease by 5 V'''
		self.nudge_voltage('x', -5)
	
	def minus10x(self):
		'''Decrease by 5 V'''
		self.nudge_voltage('x', -10)
	
	
	'''
	Y Nudge buttons
	'''

	def plus0p1y(self):
		'''Increase by 0.1 V'''
		self.nudge_voltage('y', +0.1)
	
	def plus1y(self):
		'''Increase by 1 V'''
		self.nudge_voltage('y', +1)
		
	def plus5y(self):
		'''Increase by 5 V'''
		self.nudge_voltage('y', +5)
	
	def plus10y(self):
		'''Increase by 5 V'''
		self.nudge_voltage('y', +10)
		
	def minus0p1y(self):
		'''Decrease by 0.1 V'''
		self.nudge_voltage('y', -0.1)
	
	def minus1y(self):
		'''Decrease by 1 V'''
		self.nudge_voltage('y', -1)
		
	def minus5y(self):
		'''Decrease by 5 V'''
		self.nudge_voltage('y', -5)
	
	def minus10y(self):
		'''Decrease by 5 V'''
		self.nudge_voltage('y', -10)
	
	'''
	Z Nudge buttons
	'''

	def plus0p1z(self):
		'''Increase by 0.1 V'''
		self.nudge_voltage('z', +0.1)
	
	def plus1z(self):
		'''Increase by 1 V'''
		self.nudge_voltage('z', +1)
		
	def plus5z(self):
		'''Increase by 5 V'''
		self.nudge_voltage('z', +5)
	
	def plus10z(self):
		'''Increase by 5 V'''
		self.nudge_voltage('z', +10)
		
	def minus0p1z(self):
		'''Decrease by 0.1 V'''
		self.nudge_voltage('z', -0.1)
	
	def minus1z(self):
		'''Decrease by 1 V'''
		self.nudge_voltage('z', -1)
		
	def minus5z(self):
		'''Decrease by 5 V'''
		self.nudge_voltage('z', -5)
	
	def minus10z(self):
		'''Decrease by 5 V'''
		self.nudge_voltage('z', -10)
	
	


def run():
	app = QApplication([])
	win = Window()
	win.show()
	sys.exit(app.exec_())

	

if __name__ == '__main__':
	run()
