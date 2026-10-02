import sys


def test_python_version():
    assert sys.version_info[:2] == (3, 11)


def test_core_imports():
    import pydantic
    import pandas
    import numpy
    import sklearn
    import xgboost
    import yaml