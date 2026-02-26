'''Script to auto couple/optimise optical signal using the Thorlabs MDT
piezo controller - Lawrence Rosenfeld 2017'''

from __future__ import division, print_function
from thorlabs_mdt import PiezoController
from powermeter import Powermeter, list_visa_instruments
import numpy as np
import matplotlib.pyplot as plt

def sgn(x):
    # Returns the sign of x
    if x > 0:
        return 1.
    else:
        return -1.


def print_array(array):
    # Print a python array in a matrix form for inspection
    for row in array:
        print (row)
        
        
class SignalMatrix(object):
    
    def __init__(self, size, vminx, vmaxx, vminy, vmaxy):
        self.average_size = 10
        self.init_arrays(size, vminx, vmaxx, vminy, vmaxy)
        
    
    def init_arrays(self, size, vminx, vmaxx, vminy, vmaxy):
        '''
        Initialise an array of points corresponding to the voltages
        of the piezo driver and an zero matrix of the optical signal at each
        point
        '''
        stepx = (vmaxx - vminx)/size
        stepy = (vmaxy - vminy)/size
        positions, signals = [], []
        
        for i in range(size + 1):
            row = []
            for j in range(size + 1):
                row.append((vminx + i*stepx, vminy + j*stepy))
            positions.append(row)
            signals.append([0]*size)
        
        self.raw_signals = signals
        self.positions = positions
    
    def push(self, i, j, value):
        # Push to a stack and pop the end to maintain vector size

        if self.raw_signals[i][j] == 0:
            self.raw_signals[i][j] = [value]
        else:
            self.raw_signals[i][j].insert(0, value)
            if len(self.raw_signals[i][j]) > self.average_size:
                self.raw_signals[i][j].pop()
    
    def update_raw_sig(self, i, j, value):
        # Update the value of the optical siganl at point i, j
        self.push(i, j, value)
        sig = self.raw_signals[i][j]
        return sum(sig)/len(sig)
    
    def averaged_field(self):
        # Average the list of optical sigals at each point
        self.avg_sig = []
        for row in self.raw_signals:
            avg_row = []
            for elem in row:
                if isinstance(elem, (int, float)):
                    if elem == 0:
                        avg_row.append(0)
                    else:
                        avg_row.append(elem)
                else:
                    avg_row.append(sum(elem)/len(elem))
            self.avg_sig.append(avg_row)
    
            
    
    def update_signal(self, value, voltages, update_method='average'):
        # Update the optical power at a point for a (x,y) voltage pair
        for i, row in enumerate(self.positions):
            if voltages in row:
                j = row.index(voltages)
                break
        
        else:
            raise RuntimeError('%s voltage not in signal list' % str(voltages))
        
        if update_method == 'average':
            self.update_raw_sig(i, j, value)


class LimitManager(object):
    '''
    This class checks to see if voltage positions coordinates sit inside the
    bounds of the defined grid.
    '''
    
    
    def __init__(self, position_grid):
        self.grid = position_grid
        
        self.vmin  = self.grid[0][0][0]
        self.vmax = self.grid[0][-1][1] 
        self.step = (self.vmax - self.vmin)/(len(self.grid)-1)
#         print ('Voltage step size',self.step)
        
    
    def check(self, voltages):
        # Check the validity of the (x,y) coordinates
        next = [] 
        for v in voltages:
#             print (v, self.vmin)
            if v < self.vmin:
                dv = v - self.vmin
            elif v > self.vmax:
                dv = v - self.vmax
            else:
                dv = 0.
            
            next.append( self.round_closest(v - dv, self.step) )
            
        return next
    
    def round_closest(self, a, b):
        # round a to the closest step b
        return float(round(float(a) / b) * b)


class AutoCouple(object):
    
    def __init__(self, **kwargs):
        
        # Set max voltages on piezo controller
        self.max_x_voltage = 150.
        self.max_y_voltage = 150.
        self.max_z_voltage = None
        
        max_voltages = [self.max_x_voltage ,self.max_y_voltage]
        if self.max_z_voltage is not None:
            max_voltages.append(self.max_z_voltage)
        
        # set up com port access for MDT
        self.COM = 'COM22'
        self.pc = PiezoController(MAX_VOLTAGE=max(max_voltages), port=self.COM)
#         self.pc.zero_all_axes()
        
        
        # Define parameters for SignalMatrix class
        self.volt_low_x = kwargs['volt_low_x']
        self.volt_hi_x = kwargs['volt_hi_x']
        self.volt_low_y = kwargs['volt_low_y']
        self.volt_hi_y = kwargs['volt_hi_y']
        self.size = kwargs['size']
        
#         print (volt_low, volt_hi, size)
        
        self.signals = SignalMatrix(self.size, self.volt_low_x, self.volt_hi_x, self.volt_low_y, self.volt_hi_y)
        self.limit = LimitManager(self.signals.positions)
        
#         print_array(self.signal/s.positions)         
        
        self._init_x, self._init_y, self._init_z = 0., 0., 0.#self.read_voltage()
        
        self.alpha = -3. # this is the learning rate 
        
        # intialise the powermewter
        model, serial = 'PM100D', 'P0011491'
        self.pm = Powermeter(model=model, unit="W", serial=serial)
    
    def read_voltage(self):
        return self.pc.get_voltage('x'), self.pc.get_voltage('y'), self.pc.get_voltage('z')
    
    def set_x(self, x):
        if 0. <= x <= self.max_x_voltage:
            self.pc.set_voltage('x', x - self._init_x)
        else:
            print ('Not %s is not a valid voltage'%x)

    def set_y(self, y):
        if 0. <= y <= self.max_y_voltage:
            self.pc.set_voltage('y', y - self._init_y)
        else:
            print ('Not %s is not a valid voltage'%y)

    def set_z(self, z):
        if self.max_z_voltage is None:
            print ('Cannot set the Z voltage if the max voltage is None')
            return
        if 0. <= x <= self.max_z_voltage:
            self.pc.set_voltage('z', z - self._init_z)
        else:
            print ('Not %s is not a valid voltage'%z)
    
    def update(self, xs, ys, powers):
        '''Update the position in the X-Y plane'''
        # x_(n+1) = x_n - alpha
        
        
        dx = xs[1] - xs[0] if not  xs[1] == xs[0] else 1.
        dy = ys[1] - ys[0] if not  ys[1] == ys[0] else 1.
        dP = powers[1] - powers[0]
        
#         x_new, y_new = xs[1] - self.alpha*(dP/dx), ys[1] - self.alpha*(dP/dy)
        x_new, y_new = xs[1] - self.alpha*sgn(dP/dx), ys[1] - self.alpha*sgn(dP/dy)
        
        return x_new, y_new
        
    def first_step(self, signal, x, y):
        # Try stepping in x and in y to get an idea of the gradient
        
        step = 1.0 # Volts
        powers = []
        
        self.set_x(x + step)
        powers.append(self.pm.measure())
        self.set_y(y + step)
        powers.append(self.pm.measure())
        x_new, _ = self.update([x,x+step], [0,0], [signal, powers[0]])
        _, y_new = self.update([0,0],[y,y+step], powers)
        return x_new, y_new
    
    
    def raster(self):
        '''Scan over a grid and move to the position with the highest signal'''
        field = []
        best, position = 0, (self.pc.x, self.pc.y)
        for row in self.signals.positions:
            s = []
            for voltages in row:
                x, y = voltages
                self.set_x(x)
                self.set_y(y)
                
                signal = self.pm.measure()
                if signal > best:
                    best = signal
                    position = (x, y)
#                     print ('NEW BEST!', signal, position[0], position[1])
#                     print (position)
                s.append(signal)
                
            field.append(s)
        
        self.field = field
        
#         print (position)
        self.set_x(position[0])
        self.set_y(position[1])
        
    
    def optimise(self, TOL = 0.01, verbose=True):
        '''Gradient ascent method to find local optima'''
        signal, last_signal = 0., 0.
        optimse_z = False if self.max_z_voltage is None else True
        first_move = True
        max_iter = 100
        iter = 0
        
        x, y, z = self.read_voltage()
        signal = self.pm.measure()
        
        while iter < max_iter:    
            last_signal, x_old, y_old = signal, x, y
            
            if first_move:
                x, y = self.first_step(signal, x, y)
                x, y = self.limit.check((x, y))
                first_move = False
                
            else:
                signal = self.pm.measure()
                self.signals.update_signal(signal, (x, y))
                
                x, y = self.update([x_old, x], [y_old, y], [last_signal, signal])
                
                x, y = self.limit.check((x, y))
                
            self.set_x(x)
            self.set_y(y)
            
            if verbose:
                print ('x: {:.1f}, y: {:.1f}, P: {:.3e}'.format(x,y,signal))
                
            iter += 1
    
    @property    
    def field_average(self):
        '''Average optical signals for discrete grid of positions (voltages)'''
        self.signals.averaged_field()
        self.field = self.signals.avg_sig
    
    def display(self):
        # Show a heatmap of the coupling achieved in the current optimisation
        fig, ax = plt.subplots()
        vlox, vhix = self.volt_low_x, self.volt_hi_x
        vloy, vhiy = self.volt_low_y, self.volt_hi_y
        
        field = self.field
        for i in range(len(field)):
            field[i] = field[i][::-1]
        
        ax.imshow(field, cmap=plt.cm.Reds, interpolation='none', extent=[vlox, vhix, vloy, vhiy])
        ax.set_xticks([vlox, vhix])
        ax.set_yticks([vloy, vhiy])
        plt.show()
        
if __name__ == '__main__':
#     # Initialise controller and zero software amplifier
    pc = PiezoController(MAX_VOLTAGE=150.0, port='COM22')
    pc.zero_all_axes()
#     pc.set_voltage('x', 70.)
#     pc.set_voltage('y', 70.)
     
    pc.close()
    
    
    #===========================================================================
    # vlowx, vhix = 20., 120.
    # vlowy, vhiy = 20., 120.
    # ac = AutoCouple(volt_low_x = vlowx,
    #                 volt_hi_x = vhix,
    #                 volt_low_y = vlowy,
    #                 volt_hi_y = vhiy,
    #                 size = 20)
    # ac.raster()
    # ac.display()
    #===========================================================================
    
    ## try reducing coupling range iteratively
#     for i in range(3):
#         # Now try auto coupling
#         ac.raster()
#         x,y,z = ac.read_voltage()
#         print ('best position: ', (x,y))
#         vrange_x = (ac.volt_hi_x - ac.volt_low_x)/2.
#         vrange_y = (ac.volt_low_y - ac.volt_low_y)/2.
#         ac.volt_low_x = x - vrange_x
#         ac.volt_hi_x  = x + vrange_x
#         ac.volt_low_y = y - vrange_y
#         ac.volt_hi_x  = y + vrange_y
#         ac.signals = SignalMatrix(ac.size, ac.volt_low_x, ac.volt_hi_x, ac.volt_low_y, ac.volt_hi_y)
# #    ac.optimise()
# 
    

#     sm = SignalMatrix(5, 65, 85)
#     
#     for i in range(14):
#         sm.update_signal(i, (65.0, 73.0))
#         sm.update_signal(i*3, (73.0, 73.0))
#     sm.averaged_field()
#     
#     
#     print_array (sm.positions)
#     print_array (sm.raw_signals)
#     print_array (sm.avg_sig)
#     
#     limit = LimitManager(sm.positions)
#     print(limit.check((68, 55)))   




#===============================================================================
# CODE DUMP
#===============================================================================


#         print (self.signals.positions, self.signals.raw_signals)
        
#         x,y,z = self.read_voltage()
#         while input('Please set voltages to 0V. Type y when complete: ') != 'y':
#             pass
#         for v in voltages:
#             if v > 2.0:
#                 raise TypeError('Please set voltages to 0V on the MDT controller')
#         self.set_x(x)
#         self.set_y(y)
#         if self.max_z_voltage is not None:
#             self.set_z(z)
