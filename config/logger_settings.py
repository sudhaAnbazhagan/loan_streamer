"""
Created on 11-Feb-2016
@author: sudha.a
"""
import os
from logging.config import dictConfig
import datetime

CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(CURRENT_DIR)
LOG_DIR = os.path.join(BASE_DIR, "logs")

curr_date = datetime.datetime.now()
date_now = f"{curr_date.day:02d}{curr_date.month:02d}{curr_date.year}"
log_file_path = os.path.join(LOG_DIR, f"debug_{date_now}.log")

LOG_SETTINGS = ({
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': 'Timestamp:%(asctime)s - Level:%(levelname)s - Pid:%(process)d - Module:%(module)s - LineNo:%(lineno)d - Msg:%(message)s'
        },
        'email': {
            'format': 'Timestamp: %(asctime)s\nModule: %(module)s\n'
            'Line: %(lineno)d\nMessage: %(message)s',
        },
    },
    'handlers': {
        'default': {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'DEBUG',
            'formatter': 'standard',
            'filename': 'app.log',
            'mode': 'a',
            'maxBytes': 10485760,
            'backupCount': 5
        },
    'app': {
            'class': 'logging.handlers.RotatingFileHandler',
            'level': 'DEBUG',
            'formatter': 'standard',
            'filename': log_file_path,
            'mode': 'a',
            'maxBytes': 10485760,
            'backupCount': 5
        },
    },
    'loggers': {
        'loan_streamer': {
            'handlers': ['app'],
            'formatter': 'standard',
            'level': 'INFO',
            'propagate': False
        },
        'controller': {
            'handlers': ['app'],
            'formatter': 'standard',
            'level': 'INFO',
            'propagate': False
        },
        'custom_validation': {
            'handlers': ['app'],
            'formatter': 'standard',
            'level': 'INFO',
            'propagate': False
        },
        'logics': {
            'handlers': ['app'],
            'formatter': 'standard',
            'level': 'INFO',
            'propagate': False
        },
        'exceptions': {
            'handlers': ['app'],
            'formatter': 'standard',
            'level': 'INFO',
            'propagate': False
        },
    }
})

dictConfig(LOG_SETTINGS)