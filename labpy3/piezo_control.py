# Dave Roberts 04/12/21
# Inspiration from code written by Alex Mainos
# Improved upon by Dominic Sulway 13/21/21

import __init__
from typing import Tuple, Dict
import serial
import time
import re
import numpy as np

from powermeter import Powermeter


class PiezoControllerA:
    """
    Manages serial communication with MDT693A piezo voltage controller.

    IMPORTANT:
        - The voltage of the piezo is determined by the sum of 3 contributions:
            1) External voltage source
            2) Voltage control knob
            3) Serial voltage setting
        - This means that the voltage read is not the same as the voltage set
          by serial.

    """

    _echo_cmd = "e"
    _info_cmd = "i"
    _v_max_g_cmd = "%"
    _a_cmd = "a"
    _s_cmd = "v"
    _g_cmd = "r?"
    # _v_min_s_cmd = "l"
    # _v_min_g_cmd = "l?"
    # _v_max_s_cmd = "h"
    # _v_max_g_cmd = "h?"

    v_min = 0.0

    def __init__(self,
                 serial_port: str,
                 voltage_offsets: Dict[str, float],
                #  voltage_knob: Dict[str, float],
                #  voltage_ext: Dict[str, float] = None
                 ) -> None:
        """

        Args:
            serial_port: Serial COM port e.g. COM9
            # voltage_offsets: Voltage offsets for each axis
            #                  e.g. {'x': 0.3, 'y': 0.5, 'z': 0.6}
            # voltage_knob: Voltage setting for each axis control knob
            # voltage_ext: External voltage
        """

        self.serial_conn = serial.Serial(serial_port)
        self.serial_conn.timeout = 0.2
        self.serial_conn.baudrate = 115200

        self._voltage_offsets = voltage_offsets
        # self._voltage_knob = voltage_knob

        # if voltage_ext is None:
        #     self._voltage_ext = {a: 0.0 for a in ["x", "y", "z"]}
        # else:
        #     self._voltage_ext = voltage_ext

    def _transmit(self, cmd: str) -> None:
        """
        Transmits command to piezo voltage controller.

        Args:
            cmd: Special command string.

        """
        if not self.serial_conn.is_open:
            self.serial_conn.open()

        cmd = cmd + "\r"

        self.serial_conn.write(cmd.encode('utf-8'))

    def _receive(self) -> str:
        """
        Receives response from piezo voltage controller through serial
        connection.

        Returns:
            Response string.
        """
        if not self.serial_conn.is_open:
            self.serial_conn.open()

        time.sleep(0.05)

        while self.serial_conn.in_waiting:
            response = self.serial_conn.readline().decode('utf-8')

        return response

    @staticmethod
    def _parse_value(response: str) -> float:
        """
        Extracts numerical value from string.

        Args:
            response: Response string from piezo voltage controller.

        Returns:
            Extracted numerical value from string.
        """

        value = float(re.findall(r"\d*\.?\d+", response)[0])

        return value

    def close(self) -> None:
        """Close serial port connection."""
        if self.serial_conn.is_open:
            self.serial_conn.close()

    def print_info(self) -> None:
        """Prints information about piezo voltage controller. """
        self._transmit(self._info_cmd)
        response = self._receive()

        for line in response.split("\r")[1:]:
            print(line)

        v_x = self.get_voltage("x")
        v_y = self.get_voltage("y")
        v_z = self.get_voltage("z")

        v_min = self.v_min
        v_max = self.get_voltage_max

        # v_x_min, v_x_max = self.get_voltage_limits("x")
        # v_y_min, v_y_max = self.get_voltage_limits("y")
        # v_z_min, v_z_max = self.get_voltage_limits("z")

        print(f"V_x = {v_x} V --- Range = [{v_min}, {v_max}]")
        print(f"V_y = {v_y} V --- Range = [{v_min}, {v_max}]")
        print(f"V_z = {v_z} V --- Range = [{v_min}, {v_max}]")

    def set_echo(self, status: bool) -> None:
        """
        Sets echo status of piezo voltage controller.

        Args:
            status:

        """
        self._transmit(f"{self._echo_cmd}{int(status)}")

    def get_voltage(self, axis: str) -> float:
        """
        Gets piezo voltage on specified axis.

        Args:
            axis: x, y, z

        Returns:
            Piezo voltage

        """

        if axis not in ["x", "y", "z"]:
            raise ValueError("Axis must, x, y or z.")

        self._transmit(f"{axis}{self._g_cmd}")

        voltage = self._parse_value(self._receive())

        voltage -= self._voltage_offsets[axis]

        return voltage

    def set_voltage(self,
                    axis: str,
                    voltage: float
                    ) -> None:
        """
        Sets piezo voltage for specified axis.

        Args:
            axis: x, y ,z
            voltage: Piezo voltage in V

        """
        if axis not in ["x", "y", "z"]:
            raise ValueError("Axis must, x, y or z.")

        v_min = self.v_min 
        v_max = self.get_voltage_max()

        if not (v_min <= voltage <= v_max):
            raise ValueError(f"Voltage must be in "
                             f"range {v_min} <= voltage <= {v_max}")

        # voltage_ext = self._voltage_ext[axis]
        # voltage_knob = self._voltage_knob[axis]
        voltage_serial = voltage

        if voltage_serial < 0.0:
            raise ValueError("Serial voltage must >= 0.0")

        self._transmit(f"{axis}{self._s_cmd}{voltage_serial}")

        # self._transmit(f"{axis}{self._s_cmd}{voltage}")

        time.sleep(0.05)

    def get_voltage_max(self) -> float:
        """
        # Gets min and max voltage for specified axis.

        # Args:
        #     axis: x, y, z

        # Returns:
        #     Min and max voltage

        """

        # if axis not in ["x", "y", "z"]:
        #     raise ValueError("Axis must, x, y or z.")

        # self._transmit(f"{self._v_min_g_cmd}")
        # v_min = self._parse_value(self._receive())
        # v_min = self.v_min

        # self._transmit(f"{self._v_max_g_cmd}")
        # v_max = self._parse_value(self._receive())

        # # Different firmware versions return different strings. 
        # # Either actual VMAX or 0, which corresponds to 75V
        # if v_max == 0:
        #     v_max = 75
        # elif v_max == 1:
        #     v_max = 100
        # elif v_max == 2:
        #     v_max = 150

        v_max = 75.0
        return v_max

    def scan1Daxis(self, axis, pm_serial, pm_model, del_v, v_step):

        v0 = self.get_voltage(axis = axis)
        dwell_t = 0.5

        v_min = v0 - del_v/2.
        v_max = v0 + del_v/2.
        vs = np.arange(v_min, v_max + v_step, v_step)
        v_optimal = v0

        pm = Powermeter(model = pm_model, 
                        serial = pm_serial, 
                        unit = 'mW', 
                        wavelength = 2050, 
                        averages=None)

        power = 0 
        maxpower = 0

        for v in vs:

            v_0 = v
            self.set_voltage(axis=axis, voltage = v_0)
            time.sleep(dwell_t)
            print(v_0)

            power = pm.measure()

            if power > maxpower:
                maxpower = power
                v_optimal = v_0
                print(v_optimal)

        self.set_voltage(axis = axis, voltage = v_optimal)

        return v_optimal



    def scan2Daxis(self, axis_0, axis_1, pm_serial, pm_model, del_v, v_step):

        v0_0 = self.get_voltage(axis = axis_0)
        v0_1 = self.get_voltage(axis = axis_1)
        dwell_t = 1

        v_min_0 = v0_0 - del_v/2.
        v_max_0 = v0_0 + del_v/2.
        vss_0 = np.arange(v_min_0, v_max_0 + v_step, v_step)

        v_min_1 = v0_1 - del_v/2.
        v_max_1 = v0_1 + del_v/2.
        vss_1 = np.arange(v_min_1, v_max_1 + v_step, v_step)

        v_optimal_0 = v0_0
        v_optimal_1 = v0_1

        pm = Powermeter(model = pm_model, 
                        serial = pm_serial, 
                        unit = 'mW', 
                        wavelength = 2050, 
                        averages=None)

        power = 0 
        maxpower = 0

        for vs_0 in vss_0:

            v_0 = vs_0
            self.set_voltage(axis=axis_0, voltage = v_0)
            time.sleep(dwell_t)

            for vs_1 in vss_1:

                v_1 = vs_1
                self.set_voltage(axis=axis_1, voltage = v_1)
                time.sleep(dwell_t)

                power = pm.measure()
                print(power)

                if power > maxpower:
                    maxpower = power
                    v_optimal_0 = v_0
                    v_optimal_1 = v_1
                    print(v_optimal_0, v_optimal_1)

        self.set_voltage(axis = axis_0, voltage = v_optimal_0)
        self.set_voltage(axis = axis_1, voltage = v_optimal_1)

        return v_optimal_0, v_optimal_1


    # def set_voltage_limits(self,
    #                        axis: str,
    #                        v_min: float,
    #                        v_max: float,
    #                        ) -> None:
    #     """
    #     Sets min and max voltage for specied axis.

    #     Args:
    #         axis: x, y, z
    #         v_min: Min voltage in V
    #         v_max: Max voltage in V

    #     """
    #     if axis not in ["x", "y", "z"]:
    #         raise ValueError("Axis must, x, y or z.")

    #     _v_min, _v_max = self.get_voltage_limits(axis)

    #     if v_min < _v_min or v_max > _v_max:
    #         raise ValueError(f"v_min must be >= {_v_min} and "
    #                          f"v_max must be >= {_v_max}")

    #     self._transmit(f"{axis}{self._v_min_s_cmd}{v_min}")
    #     self._transmit(f"{axis}{self._v_max_s_cmd}{v_max}")


# class PiezoControllerB(PiezoControllerA):
#     """
#     Manages serial communication with MDT693B piezo voltage controller.
#     """

#     _echo_cmd = "echo="
#     _info_cmd = "id"
#     _s_cmd = "voltage="
#     _g_cmd = "voltage?"
#     _v_min_s_cmd = "min="
#     _v_min_g_cmd = "min?"
#     _v_max_s_cmd = "max="
#     _v_max_g_cmd = "max?"


if __name__ == "__main__":

    # Wait for come decoupling
    # time.sleep(300)

    # Instansiate 
    cont_0 = PiezoControllerA(serial_port='/dev/ttyUSB18', voltage_offsets={'x':0.6, 'y':0.6, 'z':0.7})
    cont_1 = PiezoControllerA(serial_port='/dev/ttyUSB23', voltage_offsets={'x':0.6, 'y':0.6, 'z':0.5})

    # Recouple
    cont_0.scan2Daxis(axis_0 = 'y', axis_1 = 'z', pm_serial = 'P0028719', pm_model='PM100D', del_v = 10.0, v_step = 1)
    cont_1.scan2Daxis(axis_0 = 'y', axis_1 = 'z', pm_serial = 'P0028719', pm_model='PM100D', del_v = 10.0, v_step = 1)

