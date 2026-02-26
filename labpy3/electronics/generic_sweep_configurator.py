"""
The idea of this file is to contain, control and generate an input file of all the "metadata", or the configuration when running a particular sweep. This then sets up the sourcemeter accordingly, and performs the sweep as required.

The idea is that this genenerates an input file, which is then appended with the output data expected at each of the measurements performed. Is it even reasonable to do it this way? This guarantees that the devices have not been misconfigured within measurements potentially? This generates a dictionary per sweep, which can be useful, but also may not be the case. We can instead make it a small state_log of the input and the output at a particular sweep.

So this is the sweep configurator that then drives the particular devices from the list within here.
"""

import numpy as np
import itertools

# THESE UNITS ARE IN UM
default_measurement_configuration = {
    "bias": 10.0,
}

measurement_parameter_sweeps = {
    "drain_source_voltage_range": 40.0,
    "gate_source_voltage_range": 0,
}

base_configuration={
    "prefix": "sweep",
    "description": "Test description."
}

parameter_sweep_dictionary={
    "vds": np.arange(1.4, 1.9, 0.1),
    "vgs": np.arange(0.0, 1.9, 0.1),
}



def single_parameter_sweep(
        base_configuration=default_measurement_configuration,
        parameter_name="dc_bias_voltage",
        parameter_sweep_array=[],
):
    parameter_sweep_dictionary_array = []
    for parameter in parameter_sweep_array:
        modulator_design = base_configuration.copy()
        modulator_design[parameter_name] = parameter
        parameter_sweep_dictionary_array.extend([modulator_design])
        print(parameter)
    return parameter_sweep_dictionary_array


def multi_parameter_sweep_multiple(
        base_configuration=default_measurement_configuration,
        parameter_sweep_dictionary=measurement_parameter_sweeps
):
    """
    This multiparameter sweep is pretty cool, as it will generate modulator_designer list of dictionaries that comprise of all the possible combinations of your parameter sweeps. For example, if you are sweeping parameter_1 = np.arange(0, 2) = array([0, 1]), and parameter_2 = np.arange(2, 4) = array([2, 3]), then this function will generate list of dictionaries based on the default_measurement_configuration dictionary, but that will comprise of all the potential parameter combinations within this list.

    For the example above, there arould be 4 combinations [(0, 2), (0, 3), (1, 2), (1, 3)].

    If you were instead sweeping for parameter_1 = np.arange(0, 5) and parameter_2 = np.arange(0, 5), the dictionary generated would correspond to these parameter combinations of [(0, 0), (0, 1), (0, 2), (0, 3), (0, 4), (1, 0), (1, 1), (1, 2), (1, 3), (1, 4), (2, 0), (2, 1), (2, 2), (2, 3), (2, 4), (3, 0), (3, 1), (3, 2), (3, 3), (3, 4), (4, 0), (4, 1), (4, 2), (4, 3), (4, 4)].

    Make sure to use the parameter_names from default_measurement_configuration when writing up the parameter_sweep dictionary key name.
    """
    parameter_names_sweep_list = []
    parameter_sweep_values_list = []
    parameter_sweep_dictionary_array = []

    for parameter_sweep_name in parameter_sweep_dictionary.keys():
        parameter_names_sweep_list.extend([parameter_sweep_name])
        parameter_sweep_values_list.extend([parameter_sweep_dictionary[parameter_sweep_name].tolist()])
        # print(parameter_sweep_values_list)
    sweep_combinations = list(itertools.product(*parameter_sweep_values_list))

    for parameter_combination in sweep_combinations:
        configuration = base_configuration.copy()
        parameter_index = 0

        for parameter in parameter_combination:
            configuration[parameter_names_sweep_list[parameter_index]] = parameter
            parameter_index += 1
        parameter_sweep_dictionary_array.extend([configuration])

    return parameter_sweep_dictionary_array


def parameter_sweep_configuration(
    base_configuration=base_configuration,
    parameter_sweep_dictionary=parameter_sweep_dictionary
):
    """
    This function simply combines a dictionary with a particular configuration, and appends the expected sweeps to be iterated upon.
    """
    configuration = base_configuration.copy()
    configuration["meta_keys"] = list(base_configuration)
    for parameter in parameter_sweep_dictionary:
        configuration[parameter] = parameter_sweep_dictionary[parameter]
    return configuration

if __name__ == '__main__':
    print(parameter_sweep_configuration())
