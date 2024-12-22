from setuptools import setup, Extension

module = Extension('utils', sources=['utils.c'])

setup(
    name='utils',
    version='1.0',
    description='CPython extension for getting currencies',
    ext_modules=[module]
)
