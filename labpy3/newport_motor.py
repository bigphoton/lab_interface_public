'''
Created on 13 Apr 2021

@author: lr15868
'''
import pyvisa, time
import numpy as np
import matplotlib.pyplot as plt

MAX_TIMEOUT = 15
MAX_POSITION = 25

class Motor(object):
    '''
    Minimal Python serial interface for Newport SMC100 stepper motor controller
    
    Product page w/ manuals and user manuals:
    https://www.newport.com/f/smc100-single-axis-dc-or-stepper-motion-controller
    
    Example usage:
    
    >>> mot = Motor(port = 'ASRL6::INSTR')
    >>> mot.move_absolute(0.5)
    
    '''
    
    def __init__(self, port = 'ASRL6::INSTR'):
        rm = pyvisa.ResourceManager()
        self.instr = rm.open_resource(port,
                                      baud_rate=57600,
                                      timeout=2000, 
                                      data_bits=8,
                                      write_termination='\r\n')
        time.sleep(1)
        self.home()
        
    def close(self):
        self.instr.close()
        
    def __del__(self):
        self.close()
    
    def send(self, cmd):
        self.instr.write(cmd)
        
    def home(self):
        self.send('1OR')
    
    def position(self):
        self.send('1TP')
        time.sleep(0.1)
        return float(self.instr.read()[3:].strip())
    
    def move_absolute(self, pos):
        '''
        Move to a absolute position, between 0 and 1 with blocking applied while
        controller is moving towards set point
        '''
        
        if 0. <= pos <= 1.:
            self.send('1PA{:}'.format(pos*25.))
            start = time.time()
            while (abs(time.time() - start) < MAX_TIMEOUT) and abs(self.position()/25. - pos) > 0.01:
                time.sleep(0.25)
            
            time.sleep(0.25)
            
    def move(self, pos):
        '''
        Move to a motor position specified in mm 
        '''
        if 0. <= pos <= MAX_POSITION:
            self.send('1PA{:}'.format(pos))
            start = time.time()
            while (abs(time.time() - start) < MAX_TIMEOUT) and abs(self.position() - pos) > 0.01:
                time.sleep(0.25)
            
            time.sleep(0.25)
        

# Alias of move_absolute to mimic Zaber motor python script
Motor.move_fraction = Motor.move_absolute


def voa_linspace(motor, pm, start, stop, n_points):
    '''
    Generate a list of positions that give evenly spaced optical powers (in
    linear units).
    '''
    VERIFY = False
    
    if n_points == 1:
        return [start]
    
    ## Generate a list motor positions points that has even spacing in optical power ##
    positions = np.linspace(start, stop, n_points)
    powers = []
    
    # figure out conversion factors
    def convert(value):
        return 10**(value/10)
    def do_nothing(value):
        return value
    
    func = convert if pm.unit == 'dBm' else do_nothing    
    
    # Get a few points to estimate the shape of the VOA
    for p in positions:
        motor.move_fraction(p)
        powers.append(func(pm.measure()))
    
#     evenly_spaced_positions = positions
#     evenly_spaced_powers =  powers
    
    linear_interpolated_power = []
    linear_interpolated_position = []
    
    # Create big list with linear interpolation between points
    n_interpolations_pts = 201
    for i in range(len(powers)-1):
        interp = np.linspace(powers[i], powers[i+1], n_interpolations_pts)
        linear_interpolated_power += list(interp)
        
        interp = np.linspace(positions[i], positions[i+1], n_interpolations_pts)
        linear_interpolated_position += list(interp)
        
    
    # find the positions in interpolated list that correspond to even spacing
    # in optical power 
    evenly_spaced_powers = np.linspace(min(powers), max(powers), n_points)
    evenly_spaced_positions = []
    for i in range(len(evenly_spaced_powers)):
        idx = abs(linear_interpolated_power - evenly_spaced_powers[i]).argmin()
        evenly_spaced_positions.append(round(linear_interpolated_position[idx], 4))
    
    
    if VERIFY:
        # verify it works
        powers = []
        for p in evenly_spaced_positions:
            motor.move_fraction(p)
            powers.append(func(pm.measure()))
         

        plt.plot(evenly_spaced_powers, 'o')
        plt.xlabel('Measurement number')
        plt.ylabel('Power (W)')
        plt.show()
    
    
    return evenly_spaced_positions, evenly_spaced_powers


if __name__ == '__main__':
    mot = Motor()
    mot.move_absolute(0.5)
        