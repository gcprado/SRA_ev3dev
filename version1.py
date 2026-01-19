#!/usr/bin/env python3

import os
import math
from time import sleep

from ev3dev2.led import Leds
from ev3dev2.sensor import INPUT_1, INPUT_4
from ev3dev2.motor import LargeMotor, OUTPUT_B, OUTPUT_C, OUTPUT_D
from ev3dev2.sensor.lego import ColorSensor, UltrasonicSensor
from ev3dev2.sound import Sound

# Motores
ramp_motor = LargeMotor(OUTPUT_C)
left_motor = LargeMotor(OUTPUT_B)
right_motor = LargeMotor(OUTPUT_D)

# ParÃ¡metros
speed = 30
wheel_distance = 12.1  # cm - distancia entre ruedas
diameter = 5.5  # cm 2.8 width
perimeter = diameter * math.pi

def move_forward(distance_cm):
    degrees = degrees_to_move(distance_cm)
    left_motor.on_for_degrees(speed, degrees, brake=True, block=False)
    right_motor.on_for_degrees(speed, degrees, brake=True, block=True)

def degrees_to_move(distance_cm):
    return distance_cm / perimeter * 360

def turn_right():
    turn_degrees = calculate_turn_degrees(90, wheel_distance)
    left_motor.on_for_degrees(speed, turn_degrees, brake=True, block=True)
    return

def turn_left():
    turn_degrees = calculate_turn_degrees(90, wheel_distance)
    right_motor.on_for_degrees(speed, turn_degrees, brake=True, block=True)
    return

def calculate_turn_degrees(robot_turn_degrees, wheel_distance_cm):
    distance_for_robot_turn = (math.pi * wheel_distance_cm) * (robot_turn_degrees / 360.0)

def wait_until_black(color_sensor, sound):
    while color_sensor.reflected_light_intensity > 20:
        left_motor.on(speed)
        right_motor.on(speed)
    left_motor.off(brake=True)
    right_motor.off(brake=True)

    sound.beep()

def main():
    color_sensor = ColorSensor(INPUT_1)
    ultrasonic_sensor = UltrasonicSensor(INPUT_4)
    sound = Sound()

    # Avanzar hacia adelante hasta que el sensor de luz detecte negro
    wait_until_black(color_sensor, sound)

    # Girar hacia la derecha 45 grados y calcular todas las distancias y almecenarlas en un array
    # Girar luego hacia la izquierda 45 grados para volver a la posocion inicial
    # Girar luego hacia la izquierda 45 grados mas y calcular todas las distancias y almcenearase en un array
    # Determinar mediante un criterio de las distancias hacia que lado girar y cuanto hacerlo
    # Girar esa cantidad de grados
    # Avanzar hasta que deje de detectar la porteria
    # Avanzar una distancia de seguridad basada en el error
    # Liberar la pelota
    # Determinar si la menor distancia se registrio hacia el lado detecho

if __name__ == "__main__":
    main()
