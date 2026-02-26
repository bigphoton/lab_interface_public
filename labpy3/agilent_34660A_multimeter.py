import pyvisa as visa

barreto_multimeter_resource_name = 'USB0::0x2A8D::0x1601::MY53100829::0::INSTR'

class Agilent_34660A(object):
    """
    Agilent 34660A Multimeter class for controlling the instrument via PyVISA.
    """

    def __init__(self, resource_name=barreto_multimeter_resource_name,
                 keysight_visa_path="/usr/lib/x86_64-linux-gnu/libiovisa.so"):
        self.rm = visa.ResourceManager(keysight_visa_path)
        # self.rm.term_chars = '\n'
        # self.rm.baud_rate = 9600
        self.connect(resource_name)


    def connect(self, resource_name):
        self.rn = resource_name
        self.reset()


    def reset(self):
        self.inst = self.rm.open_resource(self.rn)
        self.inst.read_termination = '\n'
        self.inst.timeout = 2000  # 2 seconds
        print("Connected to: " + self.inst.query("*IDN?"))  # Print the IDN of the instrument


    def get_v(self):
        """
        Get the voltage measurement from the multimeter.
        """
        self.inst.write("MEAS:VOLT:DC?")
        return self.inst.read()
    

    def get_i(self):
        """
        Get the current measurement from the multimeter.
        """
        self.inst.write("MEAS:CURR:DC?")
        return self.inst.read()
    

    def get_cap(self):
        """
        Get the capacitance measurement from the multimeter.
        """
        self.inst.write("MEAS:CAP?")
        return self.inst.read()
    

    def get_res(self):
        """
        Get the resistance measurement from the multimeter.
        This is a 2-wire measurement.
        """
        self.inst.write("MEAS:RES?")
        return self.inst.read()
    

    def get_res_4wire(self):
        """
        Get the resistance measurement from the multimeter.
        This is a 4-wire measurement.
        """
        self.inst.write("MEAS:FRES?")
        return self.inst.read()


if __name__ == "__main__":
    multimeter = Agilent_34660A()
    print("Voltage is: " + multimeter.get_v())
    print("Current is: " + multimeter.get_i())
    print("Capacitance is: " + multimeter.get_cap())
    print("Resistance is: " + multimeter.get_res())
    print("4-wire Resistance is: " + multimeter.get_res_4wire())
    multimeter.inst.close()
