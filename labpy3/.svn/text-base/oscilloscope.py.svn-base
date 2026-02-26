import visa
from collections import OrderedDict
import numpy as np
try:
    import fig
except:
    from . import fig

DEFAULT_PORT = 'USB::0x0699::0x368::C021349::INSTR'

class Oscilloscope(object):
    '''
    Interface for Tektronics TBS1102B digital oscilloscope
    '''
    
    def __init__(self, port = DEFAULT_PORT, timeout_ms = 5000):
        
        print ('Searching for devices...')
        rm = visa.ResourceManager()
        
        self.instr = rm.open_resource(port)
        print ('Device identifies as {:}'.format(self.instr.query('*IDN?')))
        
        self.instr.timeout = timeout_ms
        
        # remove header from responses
        self.instr.write('HEAD 0')
        
        # set data to be returned in ASCII format
        self.instr.write('DAT:ENC ASCI')
        
        # set data to 16 bit
        self.set_data_width(2)
        
    
    def set_number_averages(self, navg):
        if navg not in [4,16,64,128]:
            print ('number averages must be be in [4, 16, 64, 128]')
            return
        self.instr.write('ACQ:NUMAV {:}'.format(navg))
    
    def get_number_averages(self):
        return self.instr.query('ACQ:NUMAV?').strip()
    
    def get_state(self):
        return self.instr.query('*OPC?')
    
    def start(self):
        self.instr.write('ACQ:STATE RUN')
    
    def stop(self):
        self.instr.write('ACQ:STATE STOP')
        
    def get_volt_divs(self, channel):
        return self.instr.query('CH{:}:VOL?'.format(channel))
    
    def set_volt_divs(self, channel, volts_per_div):
        self.instr.write('CH{:}:VOL {:}'.format(channel, volts_per_div))
        
    def get_acquire_mode(self):
        return self.instr.query('ACQ:MOD?')
    
    def set_acquire_mode(self, mode):
        if not mode.lower in ['SAM', 'SAMple', 'PEAK', 'PEAKdetect', 'AVE', 'AVERAGE']:
            print ('Mode {:} not recongised'.format(mode))
        self.instr.write('ACQ:MOD ')
    
    def get_trigger_settings(self):
        resp = self.instr.query('TRIG:MAI:EDGE?')
        ch, coupling, slope = resp.strip().split(';')
        return ch, coupling, slope

    def get_data_source(self):
        return self.instr.query('DAT:SOU?')
    
    def set_data_source(self, channel):
        self.instr.write('DAT:SOU CH{:}'.format(channel))
    
    def get_trace(self, channel):
        self.set_data_source(channel)
        resp = self.instr.query('CURV?')
        
        # parse response
        trace = [int(t) for t in resp.split(',')]
        return trace
    
    def get_x_settings(self):
        resp = self.instr.query('HOR?')
        n_points, time_per_div, x_offset = resp.strip().split(';')
        return int(n_points), float(time_per_div), float(x_offset)
    
    def get_y_settings(self, channel):
        resp = self.instr.query('CH{:}?'.format(channel))
        probe, current_probe, volts_per_div, y_offset, coupling, bandwidth,\
            invert, unit = resp.strip().split(';')
        return float(probe), float(current_probe), float(volts_per_div),\
             float(y_offset), coupling, bandwidth, invert, unit[1:-1]
    
    def set_data_width(self, width):
        # width = 1 -> 8 bit, width = 2 -> 16 bit
        self.instr.write('DAT:WID {:}'.format(width))
    
    def get_data_width(self):
        return self.instr.query('DAT:WID?')
    
    
    def parse_x(self):
        '''
        Generate waveform x axis vector
        '''
        n_points, time_per_div, x_offset = self.get_x_settings()
#         print ('X: {:}'.format(n_points, time_per_div, x_offset))
        
        time = np.linspace(-5*time_per_div, +5*time_per_div, n_points)
        
        return time
    
    def parse_y(self, trace, channel):
        '''
        - The range is 0 to 255 when DATa:WIDth is 1. Center screen is 127.
        - The range is 0 to 65,535 when DATa:WIDth is 2. The upper limit is
          one division above the top of the screen and the lower limit is one
          division below the bottom of the screen.
        '''
        width = int(self.get_data_width())
        
        RANGE_WIDTH_1 = 255
        RANGE_WIDTH_2 = 65535
        
        trace = np.array(trace)
        _, _, volts_per_div, y_offset, _, _, _, _ = self.get_y_settings(channel)
        
        # normalise to the data width as specified above
        if width == 1:
            scale = RANGE_WIDTH_1
        else:
            scale = RANGE_WIDTH_2
            
        # +/- 4 divs above and below centre of the scope
        trace = 4*trace*volts_per_div/scale
        
        return trace
            
            
    def plot_trace(self, channels = [1], filename = '', metadata_kvps = {}):
        
        if isinstance(channels, int):
            channels = [channels]
        
        # Generate time vector in ms
        time = self.parse_x()*1000
        
        y_settings = []
            
        traces = []
        for ch in channels:
            print ('Reading trace {:}'.format(ch))
            trace = self.get_trace(ch)
            
            trace = self.parse_y(trace, ch)
            
            traces.append(trace)
            y_settings.append( self.get_y_settings(ch) )
            
        
        plot = fig.fig(time, *traces)
        plot.x_label = 'Time (ms)'
        plot.y_label = 'Voltage (V)'
        plot.legend = ['CH{:}'.format(ch) for ch in channels]
        
        if filename:
            plot.plot(target = 'file',
                      filename = filename if filename.endswith('.pdf') else filename + '.pdf')
            
            metadata = OrderedDict()
            metadata.update(metadata_kvps)
            
            metadata['number averages'] = self.get_number_averages()
            
            n_points, time_per_div, x_offset = self.get_x_settings()            
            metadata['number datapoints'] = n_points
            metadata['time per div (ms)'] = time_per_div*1000
            metadata['x position (ms)'] = x_offset*1000
            
            ch, coupling, slope = self.get_trigger_settings()    
            metadata['trigger channel'] = ch
            metadata['trigger coupling'] = coupling
            metadata['trigger slope'] = slope
            
            for ch, ys in zip(channels, y_settings):
                probe, current_probe, volts_per_div, y_offset, coupling,\
                    bandwidth, invert, unit = ys
                metadata['CH{:} probe (V)'.format(ch)] = probe
                metadata['CH{:} current probe (A)'.format(ch)] = current_probe
                metadata['CH{:} volts per div (V)'.format(ch)] = volts_per_div
                metadata['CH{:} y position (V)'.format(ch)] = y_offset
                metadata['CH{:} coupling'.format(ch)] = coupling
                metadata['CH{:} bandwidth'.format(ch)] = bandwidth
                metadata['CH{:} invert'.format(ch)] = invert
                metadata['CH{:} unit'.format(ch)] = unit           
            
            metadata['Timestamp'] = fig.timestamp()
            
            data = [time] + traces
            csv_data = []
            for line in zip(*data):
                csv_data.append(line)
                
            fig.write_to_csv(csv_data,
                             filename = filename if filename.endswith('.csv') else filename + '.csv',
                             metadata_kvps = metadata,
                             top_labels = ['Time (ms)'] + ['CH{:} (V)'.format(ch) for ch in channels]
                             )
            
            
        else:
            plot.plot(target = 'screen')
        
        print ('done')
        
        
    def __del__(self):
        self.instr.close()
        


if __name__ == '__main__':
    scope = Oscilloscope()
    
#     path = '/Users/it062703-admin/Dropbox/SWIR/Experiments/Apparatus/'
    path = '/Users/it062703-admin/Desktop/'
#     path  = '/Users/it062703-admin/Dropbox/SWIR/Experiments/CORN05/Metallisation/OpticalLithography/TiN heaters/NL/Spectrums/'
    fn = 'test'
    metadata = OrderedDict()
    metadata['Configuration'] = 'MLL (10 dB) NDF - PC - 90:10 -> (10% out)- Autocorrelator'
    metadata['Rotation speed (Hz)'] = 5
    # Note channels are index 1 and 2 (same as on the scope)
    scope.plot_trace(channels=[1], filename = path + fn, metadata_kvps = metadata)
    