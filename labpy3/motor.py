'''
To install necessary drivers use: pip install zaber.serial
'''
import __init__
import sys, os
import glob
import serial
import math
import numpy as np
import matplotlib.pyplot as plt
from time import sleep, time
from scipy.interpolate import interp1d


from zaber.serial import *

from labpy3.fig import *
# from labpy3 import powermeter

from labpy3.powermeter import Powermeter, list_visa_instruments
from labpy3.misc import dated_folder

def serial_ports():
    """ Lists serial port names

        :raises EnvironmentError:
            On unsupported or unknown platforms
        :returns:
            A list of the serial ports available on the system
    """
    if sys.platform.startswith('win'):
        ports = ['COM%s' % (i + 1) for i in range(256)]
    elif sys.platform.startswith('linux') or sys.platform.startswith('cygwin'):
        # this excludes your current terminal "/dev/tty"
        ports = glob.glob('/dev/tty[A-Za-z]*')
    elif sys.platform.startswith('darwin'):
        ports = glob.glob('/dev/tty.*')
    else:
        raise EnvironmentError('Unsupported platform')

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
    TIMEOUT = 10.0 # seconds
    
    def __init__(self, port='/dev/ttyUSB0'):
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

def voa_linspace(motor, pm, start, stop, n_points, motor_type='zaber'):
    if n_points == 1:
        return [start]

    # Generate a list of motor positions with even spacing in optical power
    if motor_type == 'thorlabs':
        # Convert start and stop to integer steps
        start_steps = int(start)  # Assuming 34304 steps per mm
        stop_steps = int(stop)
        positions = np.linspace(start_steps, stop_steps, n_points).astype(int)
    else:
        positions = np.linspace(start, stop, n_points)

    powers = []

    def convert(value):
        return 10**(value/10)

    def do_nothing(value):
        return value

    func = convert if pm.unit == 'dBm' else do_nothing

    # Get a few points to estimate the shape of the VOA
    for p in positions:
        if motor_type == 'thorlabs':
            motor.move_absolute(p)
        else:
            motor.move_fraction(p)
        sleep(0.2)
        powers.append(func(pm.measure()))

    print(powers)
    interpolted_powers = interp1d(powers,positions, kind='linear')

    evenly_spaced_powers = np.linspace(min(powers), max(powers), n_points)
    evenly_spaced_positions = interpolted_powers(evenly_spaced_powers)
    print(evenly_spaced_positions)
    
    

    # linear_interpolated_power = []
    # linear_interpolated_position = []

    # # Create big list with linear interpolation between points
    # n_interpolations_pts = 201
    # for i in range(len(powers)-1):
    #     interp = np.linspace(powers[i], powers[i+1], n_interpolations_pts)
    #     linear_interpolated_power += list(interp)
    #     interp = np.linspace(positions[i], positions[i+1], n_interpolations_pts)
    #     linear_interpolated_position += list(interp)

    # # Find the positions in interpolated list that correspond to even spacing in optical power
    # evenly_spaced_powers = np.linspace(min(powers), max(powers), n_points)
    # evenly_spaced_positions = []
    # for i in range(len(evenly_spaced_powers)):
    #     idx = abs(np.array(linear_interpolated_power) - evenly_spaced_powers[i]).argmin()
    #     if motor_type == 'thorlabs':
    #         evenly_spaced_positions.append(int(linear_interpolated_position[idx]))
    #     else:
    #         evenly_spaced_positions.append(round(linear_interpolated_position[idx], 4))

    # # Verify it works
    # powers = []
    # for p in evenly_spaced_positions:
    #     if motor_type == 'thorlabs':
    #         motor.move_absolute(p)
    #     else:
    #         motor.move_fraction(p)
    #     powers.append(func(pm.measure()))

    return evenly_spaced_positions, evenly_spaced_powers

"""Alternate method, not using zaber.serial
JWS 09/2017

serial_port = serial.Serial('COM24', 9600, 2.0)


def transmit (command_string):
    # Ensure serial port is open
    if not serial_port.is_open:
        serial_port.open()
    
    # Write to port

    if type(command_string) == str:
        serial_port.write(command_string.encode('utf-8'))
    elif type(command_string) == bytes or type(command_string) == bytearray:
        serial_port.write(command_string)
    else:
        raise RuntimeError("command_string type, {:}, must be str or bytes or bytearray".format(type(command_string)))

    
    
def receive (length = 0):
    # Ensure serial port is open
    if not self.serial_port.is_open:
        serial_port.open()
    
    # Read from port
    lines = []
    
    if length == 0:
        
        # Check if there's anything in the input buffer
        while serial_port.in_waiting > 0:
            # Get a line from the receive buffer
            line = serial_port.readline().decode('utf-8')
            
            # No error, keep the line
            lines.append(line)
    else:
        lines = b''
        # Check if there's anything in the input buffer
        while serial_port.in_waiting > 0:
            # Get a line from the receive buffer
            line = serial_port.read()
            # No error, keep the line
            lines = lines + line
    
    return lines


def cmd(num, data, timeout = 20):
    # Home all devices
    packet = bytearray()

    packet.append(0x00)     # Device; 0x00 is all devices
    packet.append(int(num)) # Command

    data = int(data)
    if data < 0:
360.0        data = 256**4 + data # Handles negative data

    byte6 = int(data / 256**3)
    data = int(data - 256**3 * byte6)
    byte5 = int(data / 256**2)
    data = int(data - 256**2 * byte5)
    byte4 = int(data / 256)
    data = int(data - 256 * byte4)
    byte3 = int(data)


    packet.append(byte3)        # Data LSB
    packet.append(byte4)        # Data
    packet.append(byte5)        # Data
    packet.append(byte6)        # Data MSB

    print ("Transmitting: ", [b for b in packet])

    serial_port.transmit(packet)

    start_time = time.time()
    rx = b''
    while (len(rx) < 6) and ((time.time() - start_time) < timeout):
        rx += voa.receive(length = 1)
        time.sleep(0.01)

    print ("time ",time.time()-start_time)

    if rx[1] == 0xFF:
        print ("Error: Received Zaber error {:}".format(rx[2]))
    return [b for b in rx]

print ("\nHome")
print ('Home it ',cmd(1,0))

print ("\nFirmware")
print ('Firmware ',cmd(51,0))

time.sleep(2.0)

print ("\nMove")
print ('Absolute move ',cmd(20, 282624))



print ("\nClosing VOA")
serial_port.close()
"""

class VOA(object):
    
    UNITS = 'dBm'
    
    def __init__(self, motor, powermeter = None, load = True):
        '''
        :motor:
            Instantiated Motor class
        :powermeter:
            Instantiated powermeter.Powermeter class. Default is None if not
            running maximisation/calibration protocols
        :load:
            Bool, imports calibration text file if True
        '''
        self.motor = motor
        self.powermeter = powermeter
        if load:
            self.load_calibration()
    
    def calibrate(self, step_size=50, power_in = 0.0, draw=False, save=False, verbose=False):
        '''
        Calibrates and maximises the VOA using a powermeter
        :step_size:
            Integer specifying the distance moved by the motor
        :power_in:
            Input power in dBm -> used in Loss calculation for VOA if saving
            the data
        :draw:
            Bool to show a real time graph of the motor position vs. coupled
            power
        :save:
            Bool, set to True to save the dataset to text file at the end
        :verbose:
            Bool, prints out all the information if True 
        '''
        if self.powermeter is None:
            raise TypeError('powermeter.Powermeter class required for maximise method')
        
        # Assuming this is roughly aligned back some amount
        offset = 25000
        self.motor.move_rel(-offset)
#         self.motor.move_rel(-1000)
        sleep(5.0)
        
        start_position = self.motor.STARTPOS - offset
        end_position = self.motor.STARTPOS #+ offset        
        # intialise loop
        positions, powers, stdevs = [], [], []
        timeout = 0.01
        n_avg = 3
        fig = plt.figure()
        
        position = start_position
        while start_position <= position < end_position:
            if self.motor.MINPOS > (position + step_size) > self.motor.MAXPOS:
                print ('Motor has reached end of travel range... stopping scan.')
                return
            
            position = self.motor.move_rel(step_size)
            power = self.powermeter.get_statistics(n_counts=n_avg)
            if verbose:
                print('motor position:',position,
                      'power: {:.3f} {} stdev: {:.3f} {}'.format(power['mean'],
                                        self.UNITS, power['stdev'], self.UNITS))
            
            if not math.isnan(power['mean']):
                powers.append(power['mean'])
                stdevs.append(power['stdev'])
                positions.append(position)
                sleep(timeout)
            
            if draw and powers:
                plt.plot(positions,powers,color='r')
                plt.errorbar(positions,powers,yerr=stdevs,fmt='+',color='k')
                plt.xlabel('Motor position')
                plt.ylabel('Detector power ({:})'.format(self.UNITS))
                plt.draw()
                plt.pause(.001)
        
        
        if not powers:
            print('No optical coupling was achieved during the scan.')
            return
        
        
        # Find the max power
        max_power = max(powers)
        powers = np.array(powers)
        positions = np.array(positions)
        
        # Get corresponding position
        idx = powers.argmax()
        best_position = positions[idx]
        
        if best_position is not None:
            # move to that position
            print ('The best transmission was {:.3f} {}'.format(max_power, self.UNITS))
            print ('The best motor position was {}'.format(best_position))
            self.motor.move_abs(best_position)
        
        if save:
            fig.savefig(dated_folder('position_vs_power_VOA.png'), dpi=fig.dpi) 
            
            with open(dated_folder('VOA_calibration.txt'), 'w') as f:
                f.write('Motor position\t Loss (dB)\t Standard deviation (dB)\t'+\
                        ' (P_in = {} dBm, n_averages = {}) \n'.format(power_in, n_avg))

                for x, y, err in zip(*[positions, powers, stdevs]):
                    f.write('{}\t{:.4f}\t{:.4f}\n'.format(x,y-power_in,err))
    
    def load_calibration(self, filename=''):
        '''
        Loads calibration text file. If no filename specified use default file
        in the labpy3 folder.
        :filename:
            string specifying the file/path of calibration.txt
        '''
        if filename:
            path = filename
        else:
            path = os.path.join(os.path.dirname(__file__), 'VOA_calibration_MLL.txt')
        
        with open(path, 'r') as f:
            data = f.readlines()[1:]
        
        position, loss, stdev = [], [], []
        for line in data:
            p, l, s = line.strip().split('\t')
            position.append(int(p))
            loss.append(float(l))
            stdev.append(float(s))
        
        self.loss = np.array(loss)
        self.position = np.array(position)
        self.stdev = np.array(stdev)
    
    def attenuate(self, loss):
        '''
        Apply attenuation of the specified amount in dB
        :loss:
            Attenuation in dB
        '''
        if self.loss is None:
            raise RuntimeError('Calibration file not loaded')
        
        minl, maxl = min(self.loss), max(self.loss)
        if not maxl > loss > minl:
            raise RuntimeError('VOA is limited to the interval [%s, %s]' % (minl, maxl))
        
        idx = abs(self.loss - loss).argmin()
        p0, p1 = self.position[idx], self.position[idx+1]
        # Interpolate between two data points to get more accurate position
        ps = np.linspace(p0, p1, 10000)
        l0, l1 = self.loss[idx], self.loss[idx+1]
        ls = np.linspace(l0, l1, 10000)
        idx = abs(ls - loss).argmin()
        position = int(ps[idx])
        
        self.motor.move_abs(position)
        sleep(2.0)
        return position

    def norm_attenuate(self, position):
        '''
        Move the stepper motor between the travel range where 0 is start position
        and 1 is the end of the thread.
        -----
        
        position of 1.0 corresponds to 28.0416 mm full travel range
        '''
        if not 0. <= position <= 1.:
            raise RuntimeError('Position must be in the interval [0,1]')
        
        self.motor.move_fraction(position)
        
        
if __name__ == '__main__':
# #     import time
    mot = Motor(port='/dev/ttyUSB17')
#     mot.    
    mot.move_fraction(0.7)
#      
# #     for i in range(30):
# #         print ('position', i)
#         mot.move_fraction(i/30)
# #         time.sleep(0.1)
# #         
# #     quit()
#       
#    ispm_model = 'PM100D'
#    ispm_serial = 'P0028719'
#    pm = Powermeter(ispm_model, ispm_serial, unit = 'W', wavelength = 2070)
##         
#    pos, pow = voa_linspace(mot, pm, 0.7, 1.0, 10)
# #
#    plot = fig(pos, pow)
#    plot.joined = False      
#    plot.plot(target='screen')
#    print(pos)
#    print(pow)
#    quit()
##  
#      
# #     print('Available instruments...')
# # #     print(list_visa_instruments())
# # 
# # #     pmeter = list_visa_instruments()[1]
# # #     pm = Powermeter(model=pmeter["model"], unit="dBm", serial=pmeter['num'])
# # # #     print(pm.measure())
# #     
# #     print('Available COM ports:\n',serial_ports())
# #     motor = Motor(port='COM21')
# # #     motor.home()
# # #     motor.move_abs(motor.STARTPOS)
# # #     sleep(3.0)
# #     
#    voa = VOA(motor=mot, powermeter=pm, load=False)
#    voa.calibrate(step_size=10, power_in=5.45, draw=True, save=True, verbose=True)
# #     voa.attenuate(-5.)

    
  