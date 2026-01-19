#!/usr/bin/env python3

import os
import math
import time
from time import sleep

from ev3dev2.led import Leds
from ev3dev2.sensor import INPUT_1, INPUT_4
from ev3dev2.motor import LargeMotor, OUTPUT_B, OUTPUT_C, OUTPUT_D
from ev3dev2.sensor.lego import ColorSensor, UltrasonicSensor
from ev3dev2.sound import Sound

# Motores
left_motor = LargeMotor(OUTPUT_B)
right_motor = LargeMotor(OUTPUT_D)

# ====== CONFIG (ajusta a tu robot) ======
WHEEL_DIAMETER_CM = 6.5       # diámetro de rueda en cm (EV3 típico ~5.6)
WHEEL_BASE_CM     = 12.1       # distancia entre centros de ruedas (medir en cm)
speed = 15
wheel_distance = 12.1  # cm - distancia entre ruedas
wheel_to_sensor = 5  # cm - distancia entre eje de las ruedas y sensor
line_width = 2  # cm - ancho de la linea negra
diameter = 5.5  # cm 2.8 width
perimeter = diameter * math.pi

def wheel_degrees_for_robot_turn(robot_degrees: float) -> float:
    """
    Convierte grados de giro del robot (yaw) a grados que debe girar CADA RUEDA
    para hacer un giro sobre su centro.
    """
    # Longitud del arco que recorre cada rueda al girar sobre el centro:
    arc_cm = math.pi * WHEEL_BASE_CM * (robot_degrees / 360.0)

    # Circunferencia de la rueda:
    wheel_circ_cm = math.pi * WHEEL_DIAMETER_CM

    # Revoluciones de la rueda necesarias y a grados:
    wheel_revs = arc_cm / wheel_circ_cm
    return wheel_revs * 360.0

# ====== GIROS BÁSICOS ======
def turn_right(left_motor, right_motor, speed, robot_degrees: float):
    """
    Gira a la derecha 'robot_degrees' grados sobre el centro.
    """
    wheel_deg = wheel_degrees_for_robot_turn(robot_degrees)
    left_motor.on_for_degrees(speed,  wheel_deg, brake=True, block=False)
    right_motor.on_for_degrees(speed, -wheel_deg, brake=True, block=True)

def turn_left(left_motor, right_motor, speed, robot_degrees: float):
    """
    Gira a la izquierda 'robot_degrees' grados sobre el centro.
    """
    wheel_deg = wheel_degrees_for_robot_turn(robot_degrees)
    left_motor.on_for_degrees(speed, -wheel_deg, brake=True, block=False)
    right_motor.on_for_degrees(speed,  wheel_deg, brake=True, block=True)

def turn_180(left_motor, right_motor, speed):
    turn_right(left_motor, right_motor, speed, 180)

def turn_90_right(left_motor, right_motor, speed):
    turn_right(left_motor, right_motor, speed, 90)

def turn_90_left(left_motor, right_motor, speed):
    turn_left(left_motor, right_motor, speed, 90)


def motor_degrees_for_cm(distance_cm: float) -> float:
    """
    Convierte una distancia lineal (cm) a grados que debe girar la rueda.
    """
    wheel_circ_cm = math.pi * WHEEL_DIAMETER_CM
    wheel_revs = distance_cm / wheel_circ_cm
    return wheel_revs * 360.0

def drive_forward_cm(speed, distance_cm: float):
    """
    Avanza hacia delante 'distance_cm' centímetros (aprox).
    """
    deg = motor_degrees_for_cm(distance_cm)
    left_motor.on_for_degrees(speed,  deg, brake=True, block=False)
    right_motor.on_for_degrees(speed, deg, brake=True, block=True)

def move_foward_until_black(color_sensor, sound):
    while color_sensor.reflected_light_intensity > 20:
        left_motor.on(speed)
        right_motor.on(speed)
    stop()
    sound.beep()

def stop():
    left_motor.off(brake=True)
    right_motor.off(brake=True)

def center_on_black_line(color_sensor, speed,
                         direction=+1,
                         step_deg=2.0,
                         black_th=20, white_th=30,
                         search_max_deg=140.0):
    """
    Centra el sensor sobre la línea negra girando sobre su centro.
    Usa turn_right/turn_left y stop.

    direction: +1 busca girando a la derecha, -1 a la izquierda
    step_deg: paso de giro (grados del ROBOT por iteración)
    black_th: intensidad <= black_th => negro
    white_th: intensidad >= white_th => blanco (histeresis para salir del negro)
    search_max_deg: máximo giro permitido para buscar la línea
    """

    def _turn(step):
        if direction == +1:
            turn_right(left_motor, right_motor, speed, step)
        else:
            turn_left(left_motor, right_motor, speed, step)

    def _turn_back(step):
        if direction == +1:
            turn_left(left_motor, right_motor, speed, step)
        else:
            turn_right(left_motor, right_motor, speed, step)

    # 1) Buscar negro
    turned = 0.0
    while color_sensor.reflected_light_intensity > black_th and turned < search_max_deg:
        _turn(step_deg)
        turned += step_deg

    if color_sensor.reflected_light_intensity > black_th:
        stop(left_motor, right_motor)
        return False  # no encontró la línea

    # 2) Medir "ancho" angular de la franja negra (girando hasta volver a blanco)
    on_black_turn = 0.0
    while color_sensor.reflected_light_intensity < white_th and on_black_turn < search_max_deg:
        _turn(step_deg)
        on_black_turn += step_deg

    # 3) Volver la mitad para quedar centrado
    half = on_black_turn / 2.0
    _turn_back(half)

    stop()
    return True


def main():
# Inicializar sensores y motores
    color_sensor = ColorSensor(INPUT_1)
    ultrasonic_sensor = UltrasonicSensor(INPUT_4)
    sound = Sound()

# Avanzar hacia adelante hasta que el sensor de luz detecte la linea negra
    move_foward_until_black(color_sensor, sound)
    time.sleep(1)

    # Avanzar 5 cm adicionales que es la distancia entre el sensor y el eje de la ruedas
    drive_forward_cm(15, 5)
    time.sleep(1)

    ok = center_on_black_line(color_sensor, 10,
                            direction=+1, step_deg=1.5, black_th=20, white_th=30)
    if not ok:
        # prueba al otro lado si quieres
        ok = center_on_black_line(color_sensor, 10,
                                direction=-1, step_deg=1.5, black_th=20, white_th=30)


if __name__ == "__main__":
    main()
