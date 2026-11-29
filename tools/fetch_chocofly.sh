#!/bin/sh
# Fetch the Chocofly v3.0 sources (MIT, Vitaly Volkov) used to generate data/ and scad/chocofly_pcb_data.scad.
set -eu
cd "$(dirname "$0")/.."
[ -d vendor/chocofly ] || git clone --depth 1 --branch v3.0 https://github.com/vlkv/chocofly.git vendor/chocofly
echo "board : vendor/chocofly/pcb/chocofly.kicad_pcb"
echo "gerber: vendor/chocofly/pcb/chocofly_v3_0_pcb.zip"
