import pyvisa as visa

barreto_counter_resource_name = 'USB0::0x0957::0x1907::MY50001908::INSTR'

class Agilent_53230A(object):
    def __init__(self):
        self.rm = visa.ResourceManager()
        self.rm.term_chars = '\n'
        self.rm.baud_rate = 9600
        self.buffername = "\"vbuf\""


    def connect(self, resource_name=barreto_counter_resource_name):
        self.rn = resource_name
        self.reset()


    def reset(self):
        self.inst = self.rm.open_resource(self.rn)
        self.inst.timeout = 2e3  # 2 seconds
        self.inst.write("*RST")
        self.inst.write("*LANG SCPI")


    def configure_default_ac_measurement(self, channel=1):
        self.set_input_coupling(channel, 'AC')
        self.set_input_impedance(channel, 50)
        self.set_level_auto(channel, 'ON')
        self.set_slope(channel, 'POS')


    def get_id(self):
        self.inst.write("*IDN?")
        return self.inst.read()
    

    def get_freq(self, channel=1):
        self.inst.write("MEAS:FREQ? (@%d)" % channel)
        return self.inst.read()
    

    def get_total_count_timed(self, channel=1, time=1e-3):
        return self.inst.query("MEAS:TOT:TIM? %.3f, (@%d)" % (time, channel))


    def set_slope(self, channel=1, slope='POS'):
        '''
        Sets the slope for the channel. POS or NEG
        '''
        self.inst.write("INP%d:SLOP %s" % (channel, slope))

        return self.inst.query("INP%d:SLOP?" % channel)


    def set_level_auto(self, channel=1, state='ON'):
        '''
        Sets the auto level feature to ON OFF or ONCE
        '''
        self.inst.write("INP%d:LEV:AUTO %s" % (channel, state))
        return self.inst.query("INP%d:LEV:AUTO?" % channel)


    def get_level(self, channel=1, level_channel=1):
        '''
        Gets the auto level feature to ON OFF or ONCE
        '''
        return self.inst.query("INP%d:LEV%d?" % (channel, level_channel))


    def set_level_auto_relative_level(self, channel=1, level=50):
        '''
        Sets the relative level for the channel when auto level is on.
        Values are range from 10% to 90% in 5% steps.
        '''
        self.inst.write("INP%d:LEV:REL %f" % (channel, level))

        return self.inst.query("INP%d:LEV:REL?" % channel)


    def get_level_minimum(self, channel=1):
        '''
        Gets the minimum level for the channel
        '''
        return self.inst.query("INP%d:LEV:MIN?" % channel)
    

    def get_level_maximum(self, channel=1):
        '''
        Gets the maximum level for the channel
        '''
        return self.inst.query("INP%d:LEV:MAX?" % channel)


    def set_level(self, channel=1, level_channel=1, level=5):
        '''
        Sets the level for the channel, from -5V to 5V in 2.5mV steps
        '''
        self.inst.write("INP%d:LEV%d:ABS %f" % (channel, level_channel, level))


    def set_input_coupling(self, channel=1, coupling='DC'):
        '''
        Sets the input coupling for the channel. AC or DC
        '''
        self.inst.write("INP%d:COUP %s" % (channel, coupling))

        return self.inst.query("INP%d:COUP?" % channel)
                                

    def set_input_impedance(self, channel=1, impedance=50):
        '''
        Sets the input impedance for the channel. 50 or 1e6
        '''
        self.inst.write("INP%d:IMP %d" % (channel, impedance))

        return self.inst.query("INP%d:IMP?" % channel)


if __name__ == "__main__":
    freq_counter = Agilent_53230A()
    freq_counter.connect()
    print(freq_counter.get_id())

    print("Setting default AC measuremetns")
    freq_counter.configure_default_ac_measurement()
    print("Auto level: " , freq_counter.get_level())
    print(freq_counter.get_freq())

    print("Setting manual level")
    freq_counter.set_level_auto(state='OFF')
    print("Low level: ", freq_counter.get_level_minimum())
    print("High level: ", freq_counter.get_level_maximum())
    print("Setting level to 0.4V")
    freq_counter.set_level(1, 0.4)
    print(freq_counter.get_freq())

    print("Counting for 0.1 second")
    print(freq_counter.get_total_count_timed(time=0.1))
