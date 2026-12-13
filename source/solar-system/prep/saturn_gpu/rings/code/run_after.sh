#!/bin/bash
# wait for the low-phase extraction, then the 2017 extraction with ring navigation
while pgrep -f ring_lowphase.py > /dev/null; do sleep 10; done
cd ~/web_within_tmp/saturn/rings/code && NAV=1 ../../../venv/bin/python ring_colour.py > ../out/ring_colour_nav.log 2>&1
