from setuptools import setup
from setuptools import find_packages

setup(
   name='labpy3',
   version='1.0',
   description='Allows for local install of labpy3',
   author='Aidan Higgins; BigPhotonLab',
   py_modules=[],
   packages=find_packages(include=['sample', 'sample.*']),

)