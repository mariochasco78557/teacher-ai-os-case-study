---
title: "Smart greenhouse: Session 1, reading the sensors"
code: "GH-S01"
audience: students
output: "GH-S01_sensors"
---

Fictional example content.

# Session 1: Reading the sensors

## Goal

By the end of the session you can read temperature and light values from a micro:bit and show them on the display.

## Materials

- 1 micro:bit with USB cable
- 1 soil moisture sensor
- A computer with a block editor open

## Steps

1. Connect the sensor to pin P0 and ground.
2. Create a loop that reads the value every second.
3. Show the value on the LED display.
4. Write down three readings in the table below.

| Reading | Time | Value |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |

> Tip: if the value jumps around, average five readings before showing it.

## Example code

```python
from microbit import *

while True:
    display.scroll(pin0.read_analog())
    sleep(1000)
```

## Exit question

Why is a single reading not enough to decide when to water a plant?
