import pyvisa, time

import numpy as np
from scipy import interpolate
import matplotlib.pyplot as plt

TERM_CHAR = '\n'
BAUDRATE = 57600
TIMEOUT = 2000
VERBOSE = False

def str2bool(string):
    '''cast a string to a python boolean object'''
    if string == 'True':
        return True
    elif string == 'False':
        return False
    else:
        raise TypeError('str2bool must take "True" or "False" string as input')
    
def parse_log(log):
    '''
    Parse logging output into a dictionary with the same keys, but python formatted
    values
    '''
    d = {}
    log = log.split(';')
    for l in log:
        # Ignore empty strings
        if l == '':
            continue
        # Split the key/value pair into parts
        k, v = l.split('=')
        # Remove excess space and new lines
        k = k.strip()
        v = v.strip()
        
        # parse the output string to python object
        if v in ['True', 'False']:
            v = str2bool(v)
        elif '.' in v:
            v = float(v)
        else:
            v = int(v)
        
        d[k] = v
    return d


class OPO(object):
    ''' 
    Python class to control Chromacity-ps laser
    
    Chromacity Lasers RS-232 Command Set found in document:
        RS232 command set v4.docx
    '''
    
    # Do not modify these values unless you are sure!!
    _WAVELENGTH_CALIBRATION = np.array([
                    # signal idler    crystal pos   cavity offset from default value
                    (1.4,    4.04,    9000,         0),    
                    (1.425,  3.85,    13000,        0),    
                    (1.45,   3.68,    15500,        0),  
                    (1.475,  3.53,    18500,        0),    
                    (1.5,    3.39,    20900,        0),    
                    (1.525,  3.27,    22600,        0),    
                    (1.55,   3.16,    24000,        -50),    
                    (1.575,  3.06,    25600,        -250),
                    (1.6,    2.97,    27000,        -600),    
                    (1.625,  2.89,    27000,        -650),    
                    (1.65,   2.81,    28000,        -750),    
                    (1.675,  2.74,    29000,        -900),    
                    (1.7,    2.68,    30000,        -1000),    
                    (1.725,  2.62,    31000,        -1150),    
                    (1.75,   2.56,    31100,        -1250),   
                    (1.775,  2.51,    31100,        -1400),    
                    (1.8,    2.46,    31300,        -1350)    
                ])
    
    _PUMP_WL = 1.039915 # um
    
    def __init__(self, port = 'ASRL6::INSTR'):
        '''Initialise connection to the laser'''
        
        self.port = port
        rm = pyvisa.ResourceManager()
        # Initialise connection to instrument
        print ('Connecting to Chromacity OPO over RS-232...', end = ' ')
        self.instr = rm.open_resource(
                                port,
                                baud_rate = BAUDRATE,
                                timeout = TIMEOUT, 
                                write_termination = TERM_CHAR
                            )
        print ('OK')
        
        # Define our approximate calibration based of data supplied from Chromacity
        self._define_approx_calibration()
         
#         # Get our current approximate emission wavelengths for signal/idler
#         self.current_signal_wavelength = self._inv_scry(self.cavity_position())
#         self.current_idler_wavelength = self.conjugate_wavelength(self.current_signal_wavelength)
        
        return
        
    
    def __del__(self):
        '''terminate the connection during garbage collection of object'''
        self.instr.close()
        print ('Connection to Chromacity OPO terminated')
    
    
    def _define_approx_calibration(self):
        '''Set approximate wavelength cavity wavelength/position calibration
        and interpolation functions'''
        
        signal  = self._WAVELENGTH_CALIBRATION[:, 0] # Signal wavelength
        idler   = self._WAVELENGTH_CALIBRATION[:, 1] # Idler wavelength
        crystal = self._WAVELENGTH_CALIBRATION[:, 2] # Crystal position
        cavity  = self._WAVELENGTH_CALIBRATION[:, 3] # Cavity offset
        
        # Linear interpolation of experimental calibration def'd in
        # 'OPO SN200027 Tuning Data.xlsx' mapping wavelengths to crystal/cav positions
        self._scry = interpolate.interp1d(signal, crystal)
        self._scav = interpolate.interp1d(signal, cavity)
        self._icry = interpolate.interp1d(idler, crystal)
        self._icav = interpolate.interp1d(idler, cavity)
        
        # Inverse functions mapping crystal positions to wavelengths
        self._inv_scry = interpolate.interp1d(crystal, signal)
        self._inv_scav = interpolate.interp1d(cavity, signal)
        self._inv_icry = interpolate.interp1d(crystal, idler)
        self._inv_icav = interpolate.interp1d(cavity, idler)
        
        return
    
    def _cmd(self, command, value = '', is_log = False):
        '''Issue a command, format input value into string and return the parsed response,
        Private function that shouldn't be called externally to object to avoid
        unsanitised input and return formatting to the laser
        
        Args:
            command (string) - string for the RS232 command to be issued
            value (string, int) - either empty string '' to query laser, or integer
                                value that sets a laser parameter
            is_log (bool) - modifys the return string formatting to properly load
                            response into a pythond dictionary object
        
        '''
        # Figure out if we format the value into the command string
        if value == '':
            cmd_string = command
        else:
            cmd_string = command + ' {:}'.format(value)
        
        if VERBOSE:
            print ('command:', cmd_string)
        
        # Remove the issued command from the response string so we can parse the output
        start = 0 if is_log else len(command) + 1
        resp = self.instr.query(cmd_string)[start:].strip()
        
        if VERBOSE:
            print ('response:', resp)
        
        return resp
    
    def shutter(self, value = ''):
        '''
        If no value specified, then shutter status is queried
        0 – close the shutter
        1 – open the shutter
        Response True or False  –  whether the shutter is open or closed.

        '''
        if value in [0, 1, '']:
            return str2bool( self._cmd('shutter', value) )
        return None
    
    def temp_lock(self):
        '''
        Queries whether all temperatures are within tolerance.
        Response True – all temperatures ok;
        False – there is a temperature outwith its set tolerance.
        '''
        return str2bool( self._cmd('temp_lock') )
    
    def emission(self, value = ''):
        '''
        If no value specified, then emission status is queried
        value = 0 – stop laser emission
        value = 1 – start laser emission
        Response True or False  –  whether the laser is emitting radiation or not.
        Note that the laser takes a few seconds to ramp up and ramp down. Therefore,
        for example, during the ramp down period the laser diode(s) are still emitting
        radiation, so will return “emission True” immediately after “emission 0” is issued.
        A second query after this ramp down period will return “emission False”.
        '''
        if value in [0, 1, '']:
            if (value == 1) and (self.key_switch() == False):
                raise RuntimeError("Can't activate emission while key switch is off")
#             if (value == 1) and (self.interlock() == True):
#                 raise RuntimeError("Can't activate emission while interlock is disabled")
            return str2bool( self._cmd('emission', value) )
        return
        
    def interlock(self, value = ''):
        '''
        If no value specified, then interlock status is queried
        0 – clear interlock
        1 – sets interlock
        Response True or False –  whether the interlock is asserted or not.
        See Figure 1 for detail of this in operation.
        '''
        if value in [0, 1, '']:
            return str2bool( self._cmd('interlock', value) )
        return
        
    def key_switch(self):
        '''
        Queries the key switch state. The command returns True if the key is in
        ON position, False otherwise.
        '''
        return str2bool( self._cmd('key_switch') )
    
    def warmup_progress(self):
        '''
        Queries the warmup state and, under normal conditions, returns a value from
        0 to 100. In extreme conditions a value slightly below zero or above 100 may
        be returned. Note that the value 100 does not necessarily indicate that the
        temperature has reached the set point, the command “temp_lock” is used for
        that purpose.
        '''
        resp = self._cmd('warmup_progress')
        if resp != '':
            return float(resp)
        return
    
    def wait_for_warmup(self):
        '''
        Timeout until warmup operation is complete
        '''
        WARMUP_TIMEOUT = 60
        start = time.time()
        progress = self.warmup_progress()
        
        # Run while loop until warmup progress is completed, or 60 seconds has elapsed
        while (progress < 100) and ((time.time() - start) < WARMUP_TIMEOUT):
            time.sleep(0.5)
            progress = self.warmup_progress()
            
            if VERBOSE:
                print ('Warmup progress : {:5.1f}%'.format(progress))
        
        if (progress < 100):
            raise RuntimeError('Warmup did not complete and exceeded {:} s warmup timeout'.format(WARMUP_TIMEOUT))
        
        return
    
    def align_user_mode(self, value = ''):
        '''
        If no value specified, then align_user_mode status is queried
        Alters the output power to a more suitable power for aligning external
        components. Response True or False – whether the alignment mode power is
        implemented or not.
        '''
        if value in [0, 1, '']:
            resp = self._cmd('align_user_mode', value)
            if resp != '':
                return str2bool(resp)
        return
    
    def user_grating(self):
        '''
        >> Our Chromacity OPO doesn't have this feature?
        
        On lasers with user adjustable grating positions this command selects the
        grating in use. The argument is an integer between 1 and the number of grating
        positions selectable. The command returns “grating “, followed by an integer
        representing the currently selected grating, e.g.  “grating 2”.
        '''
        resp = self._cmd('user_grating')
        if resp != '':
            return int(resp)
        return
#         raise NotImplementedError('Chromacity laser does not have a grating')

    def user_grating_offset(self, value = ''):
        '''
        N.B. user_grating_offset corresponds to crystal tuning on the web interface
        
        On lasers with user adjustable grating positions, this command adjusts the
        grating position. The grating position is represented as an integer between
        0 and 65535. The argument of grating_offset is an integer offset from the
        current setting. Note that higher values may not be reachable, in which case
        the grating will be adjusted to the maximum value attainable. The command
        returns “grating_offset “ followed by the current integer representing the
        grating position.        
        '''
        if isinstance(value, int):
            if (-65535 <= value <= 65535):
                # N.B. This function has a different return format in the form of
                # 'grating_offset X\r\n' so requires special parsing
                return int( self.instr.query('user_grating_offset {:}'.format(int(value)))[len('grating_offset '):].strip() )
        elif value == '':
            # This function does not accept no value for the argument so setting 0
            # can be used to query without setting
            return int( self.instr.query('user_grating_offset 0')[len('grating_offset '):].strip() )
    
    def user_grating_position(self, target_position = ''):
        '''Go to absolute grating (crystal) position'''
        
        current_position = self.user_grating_offset()
        
        # Return the current position if target position not specified
        if target_position == '':
            return current_position
        
        # Check we're in range
        if not (0 < target_position < 65535):
            raise RuntimeError('Cannot move OPO grating position outside of range [0, 65535]')
        
        # Go to new position
        self.user_grating_offset(target_position - current_position)
        
        return target_position
    
    def crystal_offset(self, value = ''):
        '''convenience alias for user_grating_offset'''
        return self.user_grating_offset(value)
    
    def crystal_position(self, target_position = ''):
        '''convenience alias for user_grating_position'''
        return self.user_grating_position(target_position)
    
    def cavity_home(self):
        '''
        On lasers with user adjustable cavity length this command sets the cavity to
        the factory default value for the current grating. The returned value is the
        integer representation of this default position.
        '''
        resp = self._cmd('cavity_home')
        if resp != '':
            return int(resp)
        return
    
    def cavity_offset(self, value = ''):
        '''
        If no value specified, then cavity_offset status is queried
        On lasers with user adjustable cavity length this command selects adjusts the
        cavity length. Cavity length is represented as an integer between 0 and 65535.
        The argument of cavity_offset is an integer offset from the current setting.
        Note that higher values may not be reachable, in which case the cavity will
        be adjusted to the maximum value attainable. The command returns the current
        integer representing the cavity length.
        '''
        if isinstance(value, int):
            if (-65535 <= value <= 65535):
                return int( self._cmd('cavity_offset', value) )
        elif value == '':
            return int( self._cmd('cavity_offset') )
        return
    
    def cavity_position(self, target_position = ''):
        '''Go to absolute cavity position'''

        current_position = self.cavity_offset()
        
        if target_position == '':
            return current_position
        
        # Check we're in range
        if not (0 < target_position < 65535):
            raise RuntimeError('Cannot move OPO crystal position outside of range [0, 65535]')
        
        self.cavity_offset(target_position - current_position)
        
        return target_position
    
    def rep_rate_lock(self, value = ''):
        '''
        If no value specified, then rep_rate_lock status is queried
        0 – switch off rep rate locking
        1 – switch on rep rate locking
        Possible responses “rep_rate_lock_status “ followed by one of:
        “off”  –  if the rep rate locking is switched off,
        “seek” – if rep rate locking is switched on, but a lock has not yet been established,
        “lock” – rep rate locking is on and a lock fully established.
        Only available on lasers connected to a Chromacity rep rate module manufactured from 2020 onwards.
        '''
        if value in [0, 1, '']:
            return self._cmd('rep_rate_lock', value)
        return
    
    
    def laserdiode_log(self):
        '''
        Returns the status of the laser diodes. Example return statement:
        LD0_ON = True; LD0_ISET = 401.0; LD0_IMON = 0.0; LD1_ON = True;
        LD1_ISET = 6000; LD1_IMON = 0.0; 
        '''
        resp = self._cmd('laserdiode_log', is_log = True)
        return parse_log( resp )
    
    def photodiode_log(self):
        '''
        Returns the status of monitoring photo diodes. The number and specific diodes
        used vary between lasers. Example return statement:
        PD0_AVG = 0; PD1_AVG = 0; PD2_AVG = 0; PD3_AVG = 0; RF_PWR = 1525; WL_MON = 1; 
        '''
        resp = self._cmd('photodiode_log', is_log = True)
        return parse_log( resp )
    
    def steppers_log(self):
        '''
        On lasers with user adjustable cavities and crystals this statement returns
        the positions and status of the motors used to control these. The SMxST parameter
        indicates that the motor is in motion if the value is not equal to 5. Unless
        otherwise indicated SMA refers to the crystal motor and SMB to the cavity motor.
        Example return statement:
        SMAST = 5; SMAPOS = 13300; SMATGT = 13300; SMBST = 5; SMBPOS = 5500; SMBTGT = 5500;
        '''
         
        resp = self._cmd('steppers_log', is_log = True)
        return parse_log( resp )
    
    def temperature_log(self):
        '''
        Returns logging data of various monitored temperature parameters. Example
        return statement:
        BOARD_TFILTER = 31.849; BOARD_NTC = 31.055; TC0_TACTMON = 25.000;
        TC1_TACTMON = 25.020; Kp = 1.3000; Ki = 0.0025; Kd = 60.0000; PWM = 1.0000;

        '''
        resp = self._cmd('temperature_log', is_log = True)
        return parse_log( resp )
    
    
    def display_logs(self,
                     log = 'photodiode', # ['photodiode', 'temperature', 'laserdiode', 'steppers']
                     time_to_display_s = 10,
                     timeout = 0.1,
                     buffer_size = 30
                     ):
        '''Plot a log of all the current parameters'''
        
        
        if log == 'photodiode':
            def logger():
                d = self.photodiode_log()
                d.pop('PD0_AVG')
                return d
                
        elif log == 'temperature':
            def logger():
                d = self.temperature_log()
                d.pop('Kp')
                d.pop('Ki')
                d.pop('Kd')
                return d
            
        elif log == 'laserdiode':
            def logger():
                return self.laserdiode_log()
            
        elif log == 'steppers':
            def logger():
                return self.steppers_log()
        
        else:
            raise RuntimeError('Logger type {:} not recognised'.format(log))
        
        l = logger()
        n = len(l.keys())
        x, ys = [], [[] for _ in range(n)]
        
        start = time.time()
        plt.ion()
        fig, ax = plt.subplots(n, sharex = 'col')
        fig.show()
        colours = ['k', 'b', 'g', 'r', 'm', 'y']
        
        while (time.time() - start) < time_to_display_s:
            l = logger()
            x.append( time.time() - start )
            
            i = 0
            for k, v in l.items():
                ax[i].clear()
                ys[i].append(v)
                ax[i].plot(x, ys[i], '-' + colours[i], label = k)
                i += 1
            
            ax[0].get_shared_x_axes()
            ax[0].set_xticklabels([])
            fig.legend()
            fig.tight_layout()
            fig.canvas.draw()
            fig.canvas.flush_events()
            
            time.sleep(timeout)
        
        return
    
    def signal_crystal_cavity_position(self, wl):
        '''Return the approximate signal crystal and cavity position for given wavelength'''
        return int(round(float(self._scry(wl)))), int(round(float(self._scav(wl))))
    
    def idler_crystal_cavity_position(self, wl):
        '''Return the approximate idler crystal and cavity position for given wavelength'''
        return int(round(float(self._icry(wl)))), int(round(float(self._icav(wl))))
    
    def conjugate_wavelength(self, wl):
        '''Energy matching condition for conjugate beam wavelength'''
        return 1./((1./self._PUMP_WL) - (1./wl))
    
    def signal_wavelength(self, wl):
        '''Set the approximate crystal position and cavity offset for a given signal
        wavelength in microns'''
        
        if not (min(self._WAVELENGTH_CALIBRATION[:, 0]) < wl < max(self._WAVELENGTH_CALIBRATION[:, 0])):
            raise RuntimeError('Signal wavelength set outside of min/max range')
        
        # Get corresponding crystal and cavity positions from calibration and set them
        cry, cav = self.signal_crystal_cavity_position(wl)
        self.crystal_position(cry)
        self.cavity_position(cav)
        
        # Set internal class parameters for keeping track of the wavelengths we're at
        self.current_signal_wavelength = wl
        self.current_idler_wavelength = self.conjugate_wavelength(wl)
        
        return
    

    def idler_wavelength(self, wl):
        '''Set the approximate crystal position and cavity offset for a given signal
        wavelength in microns'''
        
        if not (min(self._WAVELENGTH_CALIBRATION[:, 1]) < wl < max(self._WAVELENGTH_CALIBRATION[:, 1])):
            raise RuntimeError('Signal wavelength set outside of min/max range')
        
        # Get corresponding crystal and cavity positions from calibration and set them
        cry, cav = self.idler_crystal_cavity_position(wl)
        self.crystal_position(cry)
        self.cavity_position(cav)
        
        # Set internal class parameters for keeping track of the wavelengths we're at
        self.current_signal_wavelength = self.conjugate_wavelength(wl)
        self.current_idler_wavelength = wl
        
        return
    
        
    
        

if __name__ == '__main__':
    # Example initialisation, querying the key switch status
    # displaying the temperature logs in a live plot window
    opo = OPO(port = 'COM6')
    print (opo.key_switch())
    opo.display_logs(log = 'laserdiode', time_to_display_s = 15)
        