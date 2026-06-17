"""
FinRisk Analytics — Setup & Run Script
"""
from setuptools import setup, find_packages

setup(
    name='finrisk-analytics',
    version='1.0.0',
    description='Financial Risk Management & Fraud Detection Analytics Platform',
    author='FinRisk Analytics',
    packages=find_packages(where='src'),
    package_dir={'': 'src'},
    python_requires='>=3.9',
)
