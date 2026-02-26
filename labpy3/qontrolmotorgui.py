'''
Created on 10 Jul 2020

@author: dominic
'''

import __init__
import qontrol_new
import time, sys, random
import platform,sys, pyvisa,time
from PyQt5.QtWidgets import (QApplication, QLabel, QWidget, QPushButton, QVBoxLayout, QComboBox, QMainWindow, QHBoxLayout, QGroupBox, QGridLayout, QTextEdit)
from PyQt5.QtCore import QTimer, QRect
from PyQt5.QtGui import QFont, QPalette


class Window(QMainWindow):
	'''
	This is a PyQT5 GUI interface for connecting to the Thorlabs nanomax and
	controlling/displaying values for all qontrol operated motors via MXMotor
	'''

	# Timeout in ms
	TIMEOUT = 100

	def __init__(self):
		super(Window, self).__init__()
		self.m2 = None
		self.port = None
		self.active_ch = None

	
		'''Hard coded calibration values for the channels operational on the Nanomax'''
		self.ustepall = 8
		self.vmaxall = 200
		self.modeDRV001 = 30
		self.modeNANOTEC = 21
		self.xmin0 = 1500
		self.xmax0 = 2900
		self.xmin1 = 500
		self.xmax1 = 2000
		self.xmin2 = 200
		self.xmax2 = 1600
		self.xmin3 = 600
		self.xmax3 = 3500
		self.buttons = []

		self.initUI()


	def initUI(self):
		'''Set GUI interface parameters'''
		self.setGeometry(50, 50, 400, 250)
		self.setWindowTitle("Thorlabs Nanomax Qontroller")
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

		'''Do some funky string manipulation to get the important part of the port string out for different OS'''
		if platform.system() == 'Darwin':
			for r in resources[::-1]:
				r_tidy = r.split('::')[0]
				r_tidier = r_tidy.split('.')[1]
				available_ports.addItem(r_tidier)
			self.ports = available_ports
			return self.ports
		if platform.system() == 'Linux':
			for r in resources[::-1]:
				r_tidy = r.split('::')[0]
				r_tidier = r_tidy.split('/')[2]
				available_ports.addItem(r_tidier)
			self.ports = available_ports
			return self.ports

	def layout(self):
		'''Create all of the different widgets for the layout'''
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
		
		# add our widgets
		grid.addWidget(self.list_resources(),0,0)
		grid.addWidget(self.connect,0,1)
		grid.addWidget(self.disconnect,0,2)
		
		self.group_box.setLayout(grid)
		self.grid = grid

	def connect_state(self):
		'''Apply the connection to the m2 board if button is clicked'''
		if self.connect.isChecked():
			print ('Connect pressed!')
		else:
			if self.m2 is None:
				try:
					# Sort out serial identifier for MXMotor
					self.port = self.ports.currentText()
					print ('Connecting to:', self.port)
					if platform.system() == 'Darwin':
						self.m2 = qontrol_new.MXMotor(serial_port_name = '/dev/tty.'+self.port)
					if platform.system() == 'Linux':
						self.m2 = qontrol_new.MXMotor(serial_port_name = '/dev/'+self.port)
					self.n_chs = self.m2.n_chs
					n_chs = self.m2.n_chs
					print(n_chs)
					# print('Number of channels connected: {}'.format(self.n_chs))
					# self.current_x0.setText('ch0 {}'.format(self.m2.x[0]))
					
					self._is_connected = True
					self.buttons = [None]*self.n_chs
					'''Output all initial connection settings'''
					for i in range(0, self.n_chs):
						self.active_channel = i
						current_position = self.m2.x.get_handle(i, 'X')
						max_position = self.m2.xmax.get_handle(i, 'XMAX')
						min_position = self.m2.xmin.get_handle(i, 'XMIN')
						max_velocity = self.m2.vmax.get_handle(i, 'VMAX')
						ustep = self.m2.ustep.get_handle(i, 'USTEP')
						# mode = q.mode.get_handle(i, 'MODE')

						# print('\nChannel {}'.format(i))
						# print('Currrent position of motor is {}'.format(current_position))
						# print('Minimum position of motor is {}'.format(min_position))
						# print('Maximum position of motor is {}'.format(max_position))
						# print('VMAX of motor is {} Hz'.format(max_velocity))
						# print('{} microsteps per full step\n'.format(2**ustep))
						# print('Operation mode is {}\n'.format(mode))
						# print(self.ustepall)
						# self.m2.ustep[i] = self.ustepall
						# self.m2.vmax[i] = self.vmaxall
						# self.m2.xmin[i] = self.xmin0
						# self.m2.xmax[i] = self.xmax0

						# The x0 reading
						self.current_x0 = QLabel('Ch{}: {}'.format(i, str(self.get_x0())))
						self.current_x0.setStyleSheet(" font-size: 30px; font-family: Roman; qproperty-alignment: 'AlignVCenter | AlignLeft';")
						# The x0 setter
						self.x0 = QTextEdit()
						self.x0.setText(str(self.get_x0()))
						# setattr(self, 'x{}'.format(i), QTextEdit())
						# temp = self.x0
						# temp = getattr(self, 'x{}'.format(i))
						self.x0.setGeometry(QRect(0, 0, 400, 10))
						self.x0.setFixedHeight(25)
						font = QFont()
						font.setPointSize(14)
						font.setBold(True)
						font.setWeight(75)
						self.x0.setFont(font)

						# self.set_x0 = QPushButton("Set x0")
						# self.set_x0.setDefault(False)
						# self.buttons[i] = self.set_x0
						# self.buttons[i].clicked.connect(self.update_x0)

						self.grid.addWidget(self.current_x0,i+1,0)
						self.grid.addWidget(self.x0,i+1,1)
						# self.grid.addWidget(self.set_x0,i+1,2)

				except:
					print(self.port)
					print ('Connection failed')
					raise
		# for i in range(0, self.n_chs):
		# 	if self.buttons[i].isChecked():
		# 		print(self.buttons[i])
		print(self.buttons)

	# def whats_clicked(self):
	
	def disconnect_state(self):
		'''Close the connection to m2 board if button is clicked'''
		if self.disconnect.isChecked():
			print ('Disconnect pressed!')
		else:
			print ('Disconnecting from:','/dev/tty.',self.port)
			self._is_connected = False
			
			if self.m2 is not None:
				self.m2.__del__()
				self.m2.close()
				self.m2 = None
				self.port = None			
				print ('OK')
		# TODO need to dynamically delet widgets on disconnect

	def update_x0(self):
		# print(self.buttons)
		# ch = self.active_channel
		# print(ch)
		# for i in range(0, self.n_chs):
		# 	if self.buttons[i].isChecked():
		# 		print('Button {} is checked!'.format(i))
		# '''Hard code all operational values for channel X on nanomax via Qontrol'''
		# # print(self.ustepall)
		# # self.m2.ustep[ch] = self.ustepall
		# # self.m2.vmax[ch] = self.vmaxall
		# # self.m2.xmin[ch] = self.xmin0
		# # self.m2.xmax[ch] = self.xmax0

		# '''Modify the x0 of the current chanenl and update the GUI once new x0 setting achieved'''
		# if self.m2 is not None:
		# 	try:
		# 		x0 = float(self.x0.toPlainText())
		# 		print(x0)
		# 	# 	'''Second catch, don't even execute code if x0 set is out of bounds'''
		# 	# 	print(xmin0, xmax0)
		# 	# 	if self.m2.xmin[ch] <= x0 <= self.m2.xmax[ch]:
		# 	# 		print ('moving to ', x0)
		# 		self.m2.x[ch] = x0
		# 	# 		print ('done.')
		# 	# 		self.current_x0.setText('ch0 {:8.3f}'.format(x0))
		# 	# 		print ('X0 set to : {:}'.format(x0))
		# 	# 	else:
		# 	# 		print('Input out of bounds for motor calibration')
		# 	except:
		# 		pass
	
	def get_x0(self):
		ch = self.active_channel
		'''Get the current x0 of the selected channel'''
		try:
			x0 = self.m2.x[ch]
			# print ('ch{} x0 motor at : {:}'.format(ch, x0))
			# self.current_x0.setText('{:8.3f}'.format(x0))
			# self.x0.setText('{:.3f}'.format(self.m2.x[ch]))
			return x0
		except:
			pass

def run():
	app = QApplication([])
	app.setStyle('Fusion')
	win = Window()
	win.show()
	sys.exit(app.exec_())

if __name__ == '__main__':
	run()