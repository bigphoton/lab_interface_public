import pyvisa as visa
import time

aim_tti_signal_gen_resource_name = 'ASRL/dev/ttyACM0::INSTR'  # Can change on server restart


# Device is a TTI AIM Signal Generator, model TGF4242

class aim_sig_gen(object):

    def __init__(self):
        self.rn = 0
        self.rm = visa.ResourceManager()
        self.rm.term_chars = '\n'
        self.rm.baud_rate = 9600
        self.instr = 0
        self.output = False
        self.ready = False
        self.mode = "SINE"


    def connect(self, resource_name=aim_tti_signal_gen_resource_name):
        self.rn = resource_name
        self.reset()
        self.ready = True


    def reset(self):
        self.instr = self.rm.open_resource(self.rn)
        self.instr.write("*RST")
        # self.instr.write("*LANG SCPI")  # Does not work, not needed
        self.instr.write("OUTPUT OFF")
        self.set_mode()


    def set_output(self, state):
        # ON for on or OFF for off
        if state == 1 or state == True or state == 'ON':
            self.instr.write("OUTPUT ON")
        elif state == 0 or state == False or state == 'OFF':
            self.instr.write("OUTPUT OFF")
        self.output = state


    def toggle_state(self):
        self.set_output(not self.output)
    

    def set_frequency(self, freq):
        self.instr.write("FREQ " + str(freq))


    def set_mode(self, mode="SINE"):
        """
        Set the output waveforom type, mode can be:
        SINE, SQUARE, RAMP, TRIANG, PULSE, NOISE  
        """
        available_options = ['SINE', 'SQUARE', 'RAMP', 'TRIANG', 'PULSE', 'NOISE']
        try:
            self.instr.write("WAVE " + str(mode))
            self.mode = mode
        except ValueError:
            print("Invalid mode, must be one of: ", available_options)


    def set_amplitude(self, amp):
        """
        Sets Vpp amplitude of the signal
        """
        self.instr.write("AMPL " + str(amp))


    def set_offset(self, offset):
        """
        Sets the DC offset of the signal
        """
        self.instr.write("DCOFFS " + str(offset))


    def set_low_level(self, low_level):
        """
        Sets the low level of the signal
        """
        self.instr.write("LOLVL " + str(low_level))

    
    def set_high_level(self, high_level):
        """
        Sets the high level of the signal
        """
        self.instr.write("HILVL " + str(high_level))

    
    def set_output_phase(self, phase=0):
        """
        Sets the phase of the output signal
        """
        self.instr.write("PHASE " + str(phase))


    def set_clock_source(self, source="INT"):
        """
        Sets the clock source of the signal generator. Options are INT or EXT
        """
        self.instr.write("CLKSRC " + str(source))


    def set_duty_cycle(self, duty_cycle=50):
        """
        Sets the duty cycle of the square wave signal
        """
        if self.mode != "SQUARE":
            print("Duty cycle only applies to square wave mode")
            return
        self.instr.write("SQRSYMM " + str(duty_cycle))

    

if __name__ == '__main__':
    print("Testing aimTTI Signal Generator")

    aim = aim_sig_gen()
    aim.connect()
    print("Connected to aimTTI Signal Generator")
    aim.reset()
    print("Reset aimTTI Signal Generator")
    aim.set_output(1)
    time.sleep(0.2)
    aim.set_output(0)

    aim.set_mode("SQUARE")
    aim.set_amplitude(1)
    aim.set_offset(0.5)

    aim.set_frequency(1e6)

    aim.set_clock_source("EXT")

    aim.set_duty_cycle(25)
