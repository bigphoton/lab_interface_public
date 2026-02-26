# -*- coding: utf-8 -*-
'''
Created on 13 Feb 2020

@author: lr15868
'''

import __init__
import sys, pyvisa,time
from PyQt5.QtWidgets import (QApplication, QLabel, QWidget, QPushButton, QVBoxLayout,\
							QComboBox, QMainWindow, QHBoxLayout, QGroupBox, QGridLayout, QTextEdit)
from PyQt5.QtCore import QTimer, QRect
from labpy3 import powermeter
from PyQt5.QtGui import QFont


class Window(QMainWindow):
	'''
	This is a PyQT5 GUI interface for connecting to the Thorlabs powermeters and
	displaying the current power in dBm on the screen
	'''
	# Timeout in ms
	TIMEOUT = 100
	
	def __init__(self):
		super(Window, self).__init__()
		self.pm = None
		self.serial = None
		self.port = None
		
		self.initUI()
		
		
	def initUI(self):
		'''Set GUI interface parameters'''
		self.setGeometry(50, 50, 400, 250)
		self.setWindowTitle("Thorlabs Powermeter")
		self.layout()
		
		# Initialise the app
		windowLayout = QVBoxLayout()
		windowLayout.addWidget(self.group_box) 
		self.setCentralWidget(QWidget(self))
		self.centralWidget().setLayout(windowLayout)
	
		
	def list_resources(self):
		'''List the available pyvisa resources and generate a GUI list'''
		# Load our list of resources
		rm = pyvisa.ResourceManager()
		resources = rm.list_resources()
	
		available_ports = QComboBox()
		for r in resources[::-1]:
			available_ports.addItem(r)
		
		self.ports = available_ports
		return self.ports
	
	
	def layout(self):
		'''Create all of the different widgets for the layout'''
# 		self.hbox = QHBoxLayout()
		self.group_box = QGroupBox()
		
		grid = QGridLayout()
		grid.setColumnStretch(1, 4)
		grid.setColumnStretch(2, 4)
		
		# Create connect and disconnect buttons
		self.connect = QPushButton("Connect")
		self.connect.setDefault(False)
		self.connect.clicked.connect(self.connect_state)
		
		self.disconnect = QPushButton("Disconnect")
		self.disconnect.setDefault(False)
		self.disconnect.clicked.connect(self.disconnect_state)
		
		# The power reading
		self.power_reading = QLabel('-')
		self.power_reading.setStyleSheet(" font-size: 85px; font-family: Roman; qproperty-alignment: 'AlignVCenter | AlignLeft';")
		
		# The wavelength settings
		self.wavelength = QTextEdit('2050')
		self.wavelength.setGeometry(QRect(0, 0, 100, 10))
		self.wavelength.setFixedHeight(25)
		font = QFont()
		font.setPointSize(14)
		font.setBold(True)
		font.setWeight(75)
		self.wavelength.setFont(font)
		
		self.set_wavelength = QPushButton("Set wavelength (nm)")
		self.set_wavelength.setDefault(False)
		self.set_wavelength.clicked.connect(self.update_wavelength)
		
		
		self._timer = QTimer(self)
		self._timer.start(self.TIMEOUT)
		self._timer.timeout.connect(self.update_power)
		
		# add our widgets
		grid.addWidget(self.list_resources(),0,0)
		grid.addWidget(self.connect,0,1)
		grid.addWidget(self.disconnect,0,2)
		grid.addWidget(self.wavelength,0,3)
		grid.addWidget(self.set_wavelength,0,4)
		grid.addWidget(self.power_reading,1,0)
		
		self.group_box.setLayout(grid)

		
	def connect_state(self):
		'''Apply the connection to powermeter if button is clicked'''
		if self.connect.isChecked():
			print ('Connect pressed!')
		else:
			if self.pm is None:
				try:
					self.port = self.ports.currentText()
					self.serial = self.port.split('::')[3]
					print ('Connecting to:', self.port, self.serial)
					self.pm = powermeter.Powermeter(
												model='PM100D',
												serial=self.serial,
												unit='dBm',
												wavelength=2050)
					
					self._is_connected = True
					self.update_power()
				except:
					print ('Connection failed')
			
	
	def disconnect_state(self):
		'''Close the connection to powermeter if button is clicked'''
		if self.disconnect.isChecked():
			print ('Disconnect pressed!')
		else:
			print ('Disconnecting from:', self.port, self.serial)
			self._is_connected = False
			
			if self.pm is not None:
				self.pm.__del__()
				self.pm = None
				self.serial = None
				self.port = None
				self.power_reading.setText('-')
				
				print ('OK')
			
	
	def update_power(self):
		'''Refresh the reading of the powermeter'''
		if self.pm is not None:
			power = self.pm.measure()
			print (power)
			self.power_reading.setText('{:7.4f} dBm'.format(power))
		else:
			pass
	
	def update_wavelength(self):
		'''Update the wavelength for the powermeter reading'''
		try:
			wl = int(self.wavelength.toPlainText())
			print ('Wavelength set to : {:} nm'.format(wl))
# 			self.pm.set_wavelength(wl)
		except:
			pass


def run():
	app = QApplication([])
	win = Window()
	win.show()
	sys.exit(app.exec_())

	



if __name__ == '__main__':
	run()