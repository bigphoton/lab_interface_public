import sys, os
import glob

from zaber.serial import *
import serial
from numba.typing.templates import BaseRegistryLoader
from time import sleep, time
import numpy as np
import random

def serial_ports():
    platform = sys.platform
    
    if platform == 'darwin':
        ports = glob.glob('/dev/tty.usb*')
    
    result = []
    for port in ports:
        try:
            s = serial.Serial(port)
            s.close()
            result.append(port)
        except (OSError, serial.SerialException):
            pass
    return result

timeout_msg = 'Reading from device timed out... waiting for {} s'

class Motor(object):
    
    MINPOS = 0
    MAXPOS = 282624
    STARTPOS = 118393
    TIMEOUT = 5.0 # seconds
    
    def __init__(self, port='COM21'):
        '''
        :port:
            String specifying the COM port of the Zaber motor device
        '''
        ser = BinarySerial(port,
                           timeout = self.TIMEOUT,
                           inter_char_timeout = 0.05
                           )
        self.device = BinaryDevice(ser, 1)

    
    def _exec(self, cmd, *args):
        '''
        Send a command to the motor controller
        '''
        try:
            if not args:
                if isinstance(cmd, BinaryCommand):
                    reply = self.device.send(cmd)
                else:
                    reply = cmd()
            else:
                reply = cmd(*args)
            return reply
        except:
            print (timeout_msg.format(self.TIMEOUT))
            sleep(self.TIMEOUT)

    
    def home(self):
        '''
        Sends the Zaber motor to home
        '''
        self._exec(self.device.home)
 
 
    def end(self):
        '''
        Sends the Zaber motor to max position
        '''
        self.move_fraction(1)
     
    def move_rel(self, pos):
        '''
        Move to relative position
        '''
        moverel_cmd = BinaryCommand(1, 21, pos)
        response = self._exec(moverel_cmd)
        if response is None:
            raise RuntimeError('Motor is not communicating with computer! '+\
                               'Check the power supply connection (15 V, 0.3 A).')
        else:
            return response.data
         
     
    def move_abs(self, pos):
        '''
        Move to absolute position
        '''
        moveabs_cmd = BinaryCommand(1, 20, int(pos))
        position = self._exec(moveabs_cmd)
        if position is None:
            position = self.move_rel(0)
        return position
         
         
    def move_fraction(self, pos):
        '''
        Move to a position where 0 is min, 1 is max
        '''
        if 0 >= pos >= 1:
            raise RuntimeError('fractional position is a number between 0 and 1')
        position = self.move_abs(round(pos*self.MAXPOS,4))
        return position
 
    def get_position(self):
        '''
        Return where the device thinks it is
        '''
        return self.device.get_position()

if __name__ == '__main__':
    port = serial_ports()[0]
#     print(type(port))
#     print('Available instrument at {}'.format(serial_ports()))
# 
#     incs = [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0]
#     random.shuffle(incs)
#     
    mot = Motor(port = port)
#     
#     mot.home()
#     
#     for i in incs:
#         print('Motor old position was {}'.format(str(mot.get_position())))
#         mot.move_fraction(i)
#         print('Motor is at position {}'.format(str(mot.get_position())))

    mot.home()
    