#!/usr/bin/env sh
# Settings for S's Kindle Paperwhite (10th generation) dashboard.
export WIFI_TEST_IP=${WIFI_TEST_IP:-1.1.1.1}
# Refresh every 15 minutes from 6 AM to 11:45 PM, India time.
export REFRESH_SCHEDULE=${REFRESH_SCHEDULE:-"*/15 6-23 * * *"}
export TIMEZONE=${TIMEZONE:-"Asia/Kolkata"}
# A full black-and-white flash every 4 updates keeps the screen clean.
export FULL_DISPLAY_REFRESH_RATE=${FULL_DISPLAY_REFRESH_RATE:-4}
# Overnight (more than an hour to the next update) it shows a sleeping screen.
export SLEEP_SCREEN_INTERVAL=3600
export LOW_BATTERY_REPORTING=${LOW_BATTERY_REPORTING:-false}
export LOW_BATTERY_THRESHOLD_PERCENT=10
