import os
import numpy as np
from misc import data_folder

def get_file(filename, date):
    '''
    Return the full system path of a file, in a particular dated Data folder
    '''
    path = os.path.join(data_folder(), date, filename)
    return path

def absolute_data(filename, calibration_file, temperature, plot=True):
    '''
    Corrects relative wavelength to absolute wavelength, calibrated from a
    reference laser and temperature dependent peak wavelength, which is fitted to
    an empirical model of the QCL 2050 nm laser.
    Input:
        filename - (string) csv filename to correct to absolute wavelength data
        date - (string) the date referencing the folder and the calibration file
        calibration - (string) full path to the calibration csv note must be in W not dBm
        temperature - (int/float)laser temperature in Celcius for empirical model
        plot - (bool, optional) plot the results using matplotlib
    '''
    # File IO
#     filename = get_file(filename, date)
#     calibration_file = get_file(calibration, date)
    
    # Temperature corrections of peak wavelength: 2047.62 nm + (94.9304 pm/C) 
    ref_wavelength = 2047.62 + 0.0949304*temperature
    
    # Import calibration file
    calibration = np.genfromtxt(calibration_file, delimiter=",", skip_header=5)
    # Find the maximum and step size in nanometers
    peak_power_index = calibration[:,1].argmax()
    peak_relative_wavelength = calibration[peak_power_index, 0]
    # Step size of calibration
    delta = abs(calibration[0,0] - calibration[1,0])
    
    # Load data set to correct
    data = np.genfromtxt(filename, delimiter=",", skip_header=5)
    n_datapoint = len(data[:,1])
    # Find minimum value
    relative_lambda_min = data[0,0]
    # Calculate number monochrometer steps between the shortest wavelength
    # value of data and peak power relative wavelength of the reference spectrum
    num_delta_steps = abs(peak_relative_wavelength - relative_lambda_min)/delta - 1
    # Calculate shortest absolute wavelength
    start_lambda = ref_wavelength - delta*num_delta_steps
    
    # List of absolute wavelengths
    wavelength_correction = np.array([start_lambda + x*delta for x in range(n_datapoint)])
    
    # Create wavelength corrected data set
    corrected_data = np.zeros((n_datapoint,2))
    corrected_data[:,0] = wavelength_correction
    corrected_data[:,1] = data[:,1]
        
    corrected_filename = filename.split(".csv")[0] + "corrected.csv"

    # Get header for the corrected *.csv file
    hd = []
    with open(filename, "r") as f:
        for _ in range(5):
            hd.append(f.readline())
    
    hd = "".join(hd)
    np.savetxt(corrected_filename, corrected_data, delimiter=",", header=hd)
    
    if plot:
        import matplotlib.pyplot as plt
        plt.plot(corrected_data[:,0],corrected_data[:,1])
        plt.xlabel("wavelength (nm)")
        plt.ylabel("counts/s")
        plt.xlim((min(corrected_data[:,0]), max(corrected_data[:,0])))
#         plt.show()
        fig_name = corrected_filename.split(".")[0] + ".pdf"
        plt.savefig(fig_name)

if __name__ == "__main__":
    
    # Input data
    date = "18-10-2016"
    filename = "Spectrum SuperK grating 0936 0.csv"
    calibration_file = get_file("Spectrum QCL 2050 Calibration.csv", date)
    # ref_laser_wavelength = 2050.0 # nm
    temp = 16.0 # deg C

    absolute_data(filename, date, calibration_file, temp, plot=True)
