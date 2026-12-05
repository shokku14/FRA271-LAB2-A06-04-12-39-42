# FRA271 Lab 2: Actuators

## Group Information

- Section: A
- Group: 06
- Members: 04, 12, 39, 42

## Project Overview

This repository contains experimental data, analysis
code, Simulink models, and the laboratory report
for FRA271 Lab 2: Actuators.

## Laboratory Experiments

### Lab 2.1 — Brushed DC Motor

- Current Sensor Calibration
- Torque Constant and Stall Torque
- PWM Frequency and Duty Cycle Analysis
- Motor Characteristic Curves and Efficiency
- Sign-Magnitude and Locked Anti-Phase Comparison
  (LAP simulation)
- FFT Analysis and Low-Pass Filter Design

[View DC Motor Data](./2.1_DC_Motor)

### Lab 2.2 — Stepper Motor

- STEP Frequency and Motor Speed
- Drive Mode and Microstepping Comparison
- Acceleration and Loss-Step Analysis
- Speed Collapse Threshold

[View Stepper Motor Data](./2.2_Stepper_Motor)

### Lab 2.3 — Brushless DC Motor (BLDC)

- Sensorless 6-Step Commutation
- Three-Phase Waveform Analysis
- Phase Shift and Phase Sequence
- Electrical Frequency and Mechanical Speed
- Floating, Conducting, and Zero Crossing
- Theoretical Comparison of 6-Step and FOC

[View BLDC Motor Data](./2.3_BLDC_Motor)

## Report and Source Code

| File | Description |
|---|---|
| [A06.pdf](./A06.pdf) | Final Laboratory Report |
| [A06.docx](./A06.docx) | Editable Report |
| [Analysis_Code](./Analysis_Code) | Data Analysis and Visualization |
| [MotorXploer_Step_DC.slx](./MotorXploer_Step_DC.slx) | Simulink Control Model |
| [MXS_Step_DC.png](./MXS_Step_DC.png) | Simulink Block Diagram |

## Tools and Equipment

- STM32 NUCLEO-G474RE
- MATLAB / Simulink
- Python
- DRV8825 Stepper Motor Driver
- MC Workbench / Motor Pilot
- MICSIG Oscilloscope

---
FRA271 — Lab 2: Actuators | Group A06
