import pyvisa
from collections import OrderedDict
import numpy as np
try:
    import fig
except:
    from . import fig

DEFAULT_PORT = 'ASRL3::INSTR'

class Oscilloscope(object):
    '''
    Interface for GW Instek GDS-1202B digital oscilloscope
    '''
    
    def __init__(self, port = DEFAULT_PORT, timeout_ms = 5000):
        
        print ('Searching for devices...')
        rm = pyvisa.ResourceManager()
        
        self.instr = rm.open_resource(port)
        print ('Device identifies as {:}'.format(self.instr.query('*IDN?')))
        
    
    def current_settings(self):
        '''
        Return a string of all the current settings
        '''
        return self.instr.query('*LRN?')
    
    
    def set_source(self, channel):
        '''
        Select the source channel
        
        Args:
            channel : int
        '''
        return self.instr.write(':MEASure:SOURce1 {:}'.format(channel))
    
    def get_source(self):
        '''
        Returns the currently selected source
        
        Returns:
            str [CH1, CH2]
        '''
        return self.instr.query(':MEASure:SOURce1?')
    
    def get_frequency(self):
        '''
        Get the trigger frequency of the currently selected source
        
        Returns:
            frequency (Hz) : float
        '''
        return float( self.instr.query(':TRIGger:FREQuency?') )
        
        
    def __del__(self):
        self.instr.close()
        


if __name__ == '__main__':
    scope = Oscilloscope()
    
    print ( scope.get_frequency() )
    