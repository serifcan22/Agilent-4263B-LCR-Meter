# Agilent 4263B LCR Meter

A MATLAB App Designer interface for bench measurements and a separate Python command-line experiment for sweeping an inductor across five frequencies. I developed these tools during laboratory work at Sakarya University. The interface and code comments are in Turkish.

![App Designer preview with instrument connection, measurement and deviation controls](docs/interface.png)

## MATLAB interface

[Open the MATLAB source as text](docs/lcrmetre6subatson.m.txt) or download the [original App Designer file](matlab/lcrmetre6subatson.mlapp). The source snapshot is for review. The app was saved with MATLAB R2024b.

1. Download and extract the repository. In MATLAB, open the `matlab` folder as the current folder.
2. Enter `lcrmetre6subatson` in the Command Window. The constructor builds the interface. The connection callback runs when you press **Cihaza Bağlan**.
3. For bench use, install Instrument Control Toolbox and the VISA and GPIB drivers for your adapter. Use `visadevlist` to identify your instrument. Replace the example address `GPIB0::17::INSTR` with the correct resource.
4. Connect and verify the instrument identity. Select the measurement mode, secondary parameter, frequency and test level in mV. Confirm that the settings suit the component before pressing **Başlat**. **Bağlantıyı Kes** disconnects the instrument.

## Python sweep

[python/lcr_sweep.py](python/lcr_sweep.py) is a recovered console script. It uses PyVISA over GPIB. It requests inductance and Q, resistance and reactance, then impedance magnitude and phase at 100 Hz, 120 Hz, 1 kHz, 10 kHz and 100 kHz.

**Before running**, check the instrument model and command set. The recovered file had a multimeter filename but contains impedance commands. Its compatibility with the 4263B has not been verified. It sends `*RST;*CLS` and sets a 1 V test level. Check the address, component rating and bench configuration first. Some parsing failures return zero, so verify unexpected zeros on the instrument.

With a compatible VISA backend installed, set `LCR_ADDRESS` and `SECILEN_MOD` (LS or LP) in the script. From the repository root, run:

```sh
python -m pip install pyvisa
python python/lcr_sweep.py
```

## Verification

The preview is embedded in the original MATLAB file. It shows the layout, not a live measurement. The Python script passed a syntax check. This archive has not been bench-tested against a connected instrument.
