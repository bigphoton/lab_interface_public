from datetime import datetime
import pandas as pd
import numpy as np
import time
from labpy3.electronics.generic_sweep_configurator import parameter_sweep_configuration
from labpy3.keithley_2450 import keithley_2450, bpla_keitley_2450_resource_name, wetlab_keitley_2450_resource_name
from labpy3.DMM6500 import DMM6500
from labpy3.DMM6500_SCPI import Function
# from labpy3.DMM6500 import DMM6500
import pyvisa as visa
import qontrol

DMM6500_resource_name = 'USB::0x05e6::0x6500::04394796::INSTR'

example_sweep_configuration = parameter_sweep_configuration(
    base_configuration={
        "prefix": "sweep",
        "description": "Test description."
    },
    parameter_sweep_dictionary={
        "vds": np.arange(1.4, 1.9, 0.1),
        "vgs": np.arange(0.0, 1.9, 0.1),
    }
)

class SourcemeterSweep:
    """
    The goal of this class is that we have a generic input set of data that we can then feed into the devices. This aims to generalise the sources so we can input the data onto a given set of devices, and generates an input file that we can then compare with the data.
    """
    def __init__(
            self,
            driver_a=None,
            driver_b=None,
            driver_a_resource_name=wetlab_keitley_2450_resource_name,
            driver_b_resource_name=bpla_keitley_2450_resource_name,
            measurement_a=None,
            configuration=example_sweep_configuration,
            driver_a_parameter_name="vgs",
            driver_b_parameter_name="vds",
            driver_a_parameter_type="v",  # v or i or v_corr
            driver_b_parameter_type="v",  # v or i or v_corr
            driver_a_i_limit=90e-3,
            driver_b_i_limit=90e-3,
            single_sweep_configuration=False,
            driver_a_resistance_poly=None,
            driver_b_resistance_poly=None,
            temperature=None,
            qontrol_port_name=None,
            qontrol_reset_enable=False,
            skip_vgs_vds_check=False,
            driver_a_set_enable=False,  # Will toggle driver_a to set any latch elements
            driver_b_reset_enable=False  # Will toggle driver_b to reset any latch elements
            ):
        
        self.skip_vgs_vds_check = skip_vgs_vds_check
        self.driver_a = driver_a
        self.driver_b = driver_b
        self.driver_a_resource_name = driver_a_resource_name
        self.driver_b_resource_name = driver_b_resource_name
        self.measurement_log = measurement_a
        self.single_sweep_configuration = single_sweep_configuration

        self.configuration = configuration
        self.driver_a_parameter_type = driver_a_parameter_type
        self.driver_b_parameter_type = driver_b_parameter_type
        self.driver_a_parameter_name = driver_a_parameter_name
        self.driver_b_parameter_name = driver_b_parameter_name

        self.driver_a_resistance_poly = driver_a_resistance_poly
        self.driver_b_resistance_poly = driver_b_resistance_poly

        self.temperature = temperature

        self.output_state = False

        self.driver_a_set_enable = driver_a_set_enable
        self.driver_b_reset_enable = driver_b_reset_enable

        self.qontrol_reset_enable = qontrol_reset_enable
        if qontrol_reset_enable:
            self.qontrol = qontrol.QXOutput(serial_port_name = qontrol_port_name, response_timeout = 0.1)

        if driver_a is None:
            self.__init_devices__()
            self.__connect__()
        else:
            self.connect_measurement_a()
        self.__init_log__()
        self.__init_meta_log()
        if not self.single_sweep_configuration:
            if driver_b is None:
                self.__init_sourcemeter_b__()
        self.set_current_limit(driver_a_i_limit, driver_b_i_limit)


    def __init_devices__(self):
        if self.check_invalid(self.driver_a):
            self.driver_a = keithley_2450()
        

    def __connect__(self):
        self.driver_a.connect(resource_name=self.driver_a_resource_name)
        print("Succesfully connected to SMU_A")
        self.connect_measurement_a()
 

    def connect_measurement_a(self):
        self.measurement_a = DMM6500(visa.ResourceManager().open_resource(DMM6500_resource_name, 
                                                                        open_timeout=1e4))
        self.measurement_a.reset()
        # Put the multimeter into the correct mode
        self.measurement_a.function = Function.DC_VOLTAGE  
        time.sleep(1)  # Multimeter USB pipe error if done too fast
        # Do a dummy measurement as multimeter typically fails on first
        try:
            self.measurement_a.measure()
        except:
            pass
        print("Succesfully connected to MM_A")


    def __init_sourcemeter_b__(self):
        if self.check_invalid(self.driver_b):
            self.driver_b = keithley_2450()
        self.driver_b.connect(resource_name=self.driver_b_resource_name)


    def __init_log__(self):
        """
        The data in this sourcemeter sweep corresponds to a 1D array of metrics for a 1D array of inputs, so can be represented as a single line. As such, the meta configuration is different accordingly.
        """
        self.set_log = {
            "driver_a_v_set": None,
            "driver_a_i_set": None,
            "driver_b_v_set": None,
            "driver_b_i_set": None,
        }
        self.meta_log = {}
        self.measurement_log = {}
        self.state_log = {}
        self.log = list()


    def __init_meta_log(self):
        for key in self.configuration["meta_keys"]:
            self.meta_log[key] = self.configuration[key]
        self.prefix = self.meta_log["prefix"] # Must always be there


    @staticmethod
    def check_invalid(device):
        if device:
            "If we have a device, then we know it is valid, so we do not have to assign it to a default connection"
            return False
        else:
            "If we do not have a valid device, then we have to make the default assignment"
            return True


    def check_ready(self):
        print("Driver A: " + str(self.driver_a.ready))
        print("Driver B: " + str(self.driver_b.ready))
        # print("Measure A: " + str(self.measurement_a.ready))


    @property
    def data(self):
        return pd.DataFrame(self.log)

    def set_temperature(self, temperature=None):
        self.temperature = temperature


    def log_measurement(self):
        self.measure()
        if self.single_sweep_configuration:
            self.measurement_log = {
                "driver_a_v": self.driver_a_v,
                "driver_a_i": self.driver_a_i,
                "measurement_a_v": self.measurement_a_v,
                "time": datetime.now().strftime("%Y_%m_%d_%H_%M_%S_%f")
            }
        else:
            self.measurement_log = {
                "driver_a_v": self.driver_a_v,
                "driver_a_i": self.driver_a_i,
                "measurement_a_v": self.measurement_a_v,
                "driver_b_v": self.driver_b_v,
                "driver_b_i": self.driver_b_i,
                "temperature": self.temperature,  # TODO: Get new temperature each time
                "time": datetime.now().strftime("%Y_%m_%d_%H_%M_%S_%f"),
                "driver_a_parameter_type": self.driver_a_parameter_type,  # Log what type of mode it is in
                "driver_b_parameter_type": self.driver_b_parameter_type
            }
        print(self.measurement_log)
        self.save_log()
        return self.state_log


    def measure(self):
        time.sleep(0.1)
        self.driver_a_v = self.driver_a.get_v()
        self.driver_a_i = self.driver_a.get_i()
        self.measurement_a_v = self.measurement_a.measure()

        if not self.single_sweep_configuration:
            self.driver_b_v = self.driver_b.get_v()
            self.driver_b_i = self.driver_b.get_i()
        else:
            self.driver_b_v = None
            self.driver_b_i = None


    def toggle_output(self):
        self.output_state = not self.output_state
        self.driver_a.set_output(self.output_state)
        self.driver_b.set_output(self.output_state)


    def save_log(self):
        self.state_log = {}
        self.state_log.update(self.measurement_log)
        self.state_log.update(self.set_log)
        self.state_log.update(self.meta_log)
        self.log.append(self.state_log)


    def save_file(self, prefix="sweep_", folder="data/"):
        self.data.to_csv(folder + prefix + datetime.now().strftime("%Y_%m_%d_%H_%M_%S_%f") + ".csv")


    def set(self,
            driver_a_v_set=None,
            driver_a_i_set=None,
            driver_b_v_set=None,
            driver_b_i_set=None,
            ):

        self.set_log = {
            "driver_a_v_set": driver_a_v_set,
            "driver_a_i_set": driver_a_i_set,
            "driver_b_v_set": driver_b_v_set,
            "driver_b_i_set": driver_b_i_set,
        }

        if self.driver_a_parameter_type == ("v" or "V"):
            self.driver_a.set_v(driver_a_v_set)
        elif self.driver_a_parameter_type == ("i" or "I"):
            self.driver_a.set_i(driver_a_i_set)
        elif self.driver_a_parameter_type == ("v_corr"):
            self.driver_a.controlled_voltage_set(driver_a_v_set, self.get_resistance('driver_a'))        

        if not self.single_sweep_configuration:
            if self.driver_b_parameter_type == ("v" or "V"):
                self.driver_b.set_v(driver_b_v_set)
            elif self.driver_b_parameter_type == ("i" or "I"):
                self.driver_b.set_i(driver_b_i_set)
            elif self.driver_b_parameter_type == ("v_corr"):
                self.driver_b.controlled_voltage_set(driver_b_v_set, self.get_resistance('driver_b'))


    def get_resistance(self, driver):
        if self.temperature is None:
            print("Temperature not set")
            return
        else:
            temperature = self.temperature

        if driver == 'driver_a':
            poly = self.driver_a_resistance_poly
        elif driver == 'driver_b':
            poly = self.driver_b_resistance_poly

        resistance = np.polyval(poly, temperature)

        return resistance


    def set_current_limit(self,
                          driver_a_i_limit=0.09,
                          driver_b_i_limit=0.09):
        self.driver_a.set_i_limit(driver_a_i_limit)
        if not self.single_sweep_configuration:
            self.driver_b.set_i_limit(driver_b_i_limit)


    def verify_set(self):
        """
        Connect positive driver_a to measurement_a
        """
        self.driver_a.set_v(0.0)


    def sweep(self, disconnect=False):
        # Be careful that Vgs !> Vds
        if not self.single_sweep_configuration:
            for v_b_i in self.configuration[self.driver_b_parameter_name]:
                if self.qontrol_reset_enable:
                    self.qontrol_reset()
                if self.driver_b_reset_enable:
                    self.run_driver_b_reset()
                for v_a_i in self.configuration[self.driver_a_parameter_name]:
                    if v_a_i < v_b_i:
                        self.set(driver_a_v_set=v_a_i,
                                driver_b_v_set=v_b_i)
                        self.log_measurement()
                        self.driver_a.set_output(True)
                        self.driver_b.set_output(True)
                    elif self.skip_vgs_vds_check:
                        # print("Outputting anyway!")
                        self.set(driver_a_v_set=v_a_i,
                                driver_b_v_set=v_b_i)
                        self.log_measurement()
                        self.driver_a.set_output(True)
                        self.driver_b.set_output(True)
                    else:
                        print("Not outputted vgs > vds")
                        # self.driver_a.set_output(False)
                        # self.driver_a.set_output(False)

        else:
            for v_a_i in self.configuration[self.driver_a_parameter_name]:
                    self.set(driver_a_v_set=v_a_i)
                    self.log_measurement()
                    self.driver_a.set_output(True)
        self.driver_a.set_output(False)
        
        if not self.single_sweep_configuration:
            self.driver_b.set_output(False)

        if disconnect:
            self.driver_a.rm.close()
            if not self.single_sweep_configuration:
                self.driver_b.rm.close()
            self.measurement_a.r.close()


    def qontrol_reset(self):
        # Need to make sure device is powered
        self.set(driver_a_v_set=0, driver_b_v_set=1.8)
        self.qontrol.set_all_values(para='V', values=0)
        self.qontrol.set_value(ch=1, para='V', new=1.7)
        time.sleep(0.1)
        self.qontrol.set_all_values(para='V', values=0)


    def run_driver_b_reset(self):
        self.driver_a.set_v(0)  # Set all inputs low for 100ms
        self.driver_b.set_v(0)
        time.sleep(0.1)
        self.driver_b.set_v(1.8)  # Set reset pin high for 100ms
        time.sleep(0.1)
        self.driver_b.set_v(0.1)  # Set reset pin low


    def run_driver_a_set(self):
        self.driver_a.set_v(0)  # Set all inputs low for 100ms
        self.driver_b.set_v(0)
        time.sleep(0.1)
        self.driver_a.set_v(1.8)  # Set set pin high for 100ms
        time.sleep(0.1)
        self.driver_a.set_v(0.1)  # Set set pin low      


    # def sweep_resistance_correct(self):
    #     # This sweep generates the appropriate voltages to counteract resistive losses on the wiring
    #     # with regard to the source current
    #     # Be careful that Vgs !> Vds
    #     if not self.single_sweep_configuration:
    #         for v_b_i in self.configuration[self.driver_b_parameter_name]:
    #             for v_a_i in self.configuration[self.driver_a_parameter_name]:
    #                 if v_a_i < v_b_i:
    #                     self.set(driver_a_v_set=v_a_i,
    #                             driver_b_v_set=v_b_i)
    #                     self.log_measurement()
    #                     self.driver_a.set_output(True)
    #                     self.driver_b.set_output(True)
    #                 else:
    #                     print("Not outputted vgs > vds")
    #                     # self.driver_a.set_output(False)
    #                     # self.driver_a.set_output(False)
    #     else:
    #         for v_a_i in self.configuration[self.driver_a_parameter_name]:
    #                 self.set(driver_a_v_set=v_a_i)
    #                 self.log_measurement()
    #                 self.driver_a.set_output(True)
    #     self.driver_a.set_output(False)
        
    #     if not self.single_sweep_configuration:
    #         self.driver_b.set_output(False)



if __name__ == '__main__':
    folder = r'/home/ah17712/Dropbox/SWIR/Experiments/BLUETUBE/HARDWARE_TESTS/sourcemeter_testing/'
    file = "SMU_Sweep_No_Connect"

    smu_sweep = SourcemeterSweep()
    smu_sweep.sweep()
    smu_sweep.save_file(prefix=file, folder=folder)
