#!/usr/bin/env python3

from math import pi
from time import sleep
from ev3dev2.motor import LargeMotor, MediumMotor, OUTPUT_B, OUTPUT_D, OUTPUT_A
from ev3dev2.sensor import INPUT_1, INPUT_4
from ev3dev2.sensor.lego import ColorSensor, UltrasonicSensor
from ev3dev2.sound import Sound
from ev3dev2.led import Leds

# Inicializar motores, sensores y altavoz
left_motor = LargeMotor(OUTPUT_B)
right_motor = LargeMotor(OUTPUT_D)
ramp_motor = MediumMotor(OUTPUT_A)
color_sensor = ColorSensor(INPUT_1)
ultrasonic_sensor = UltrasonicSensor(INPUT_4)
sound = Sound()
leds = Leds()

# Parametros
speed = 20
wheel_radius = 2.8
perimeter = 2 * pi * wheel_radius
axle_track = 12
wheel_to_sensor = 5.5
line_width = 2
light_threshold = 20
security_distance = 40
approach_distance = 25

friction_coefficient = 0.875 #floor, cristal, table

# ---------------------------
# HELPER FUNCTIONS
# ---------------------------
def degrees_to_move(distance_cm):
    return distance_cm / perimeter * 360

def degrees_to_turn(turn_degrees):
    return (axle_track / (2 * wheel_radius)) * turn_degrees * friction_coefficient

def wait_and_beep(seconds=1):
    sleep(seconds)
    sound.beep()

def stabilize():
    sleep(0.25)

def detect_line_side(max_turn_degrees=75):
    """
    Gira hacia la izquierda y derecha hasta detectar la linea.
    Retorna "left" o "right" dependiendo de dónde se encuentre la línea.
    """
    initial_pos = 0  # asumimos que estamos sobre la línea
    side = ""

    # Giro a la izquierda
    light_level_left = turn_and_detect(-max_turn_degrees)  # negativo = giro a la izquierda

    # Vuelve al centro
    turn_in_place(max_turn_degrees)

    # Giro a la derecha
    light_level_right = turn_and_detect(max_turn_degrees)

    # Vuelve al centro
    turn_in_place(-max_turn_degrees)

    if light_level_left < light_level_right:
        side = "left"
    else:
        side = "right"

    return side

def invert_side(side):
    if side == "left":
        return "right"
    else:
        return "left"

def shoot():
    stabilize()
    ramp_motor.on_for_degrees(speed, 60, brake=True, block=True)
    for i in range(5):
        # Alternar entre rojo y verde
        if i % 2 == 0:
            leds.set_color('LEFT', 'RED')
            leds.set_color('RIGHT', 'RED')
        else:
            leds.set_color('LEFT', 'GREEN')
            leds.set_color('RIGHT', 'GREEN')

        sound.beep()
        print("GOL GOL GOL GOL GOL")
        sleep(0.1)

    # Apagar LEDs al terminar
    leds.all_off()

# ---------------------------
# Movimiento hacia adelante y retroceso
# ---------------------------
def move_forward(distance_cm):
    stabilize()
    degrees = degrees_to_move(distance_cm)
    left_motor.on_for_degrees(speed, degrees, brake=True, block=False)
    right_motor.on_for_degrees(speed, degrees, brake=True, block=True)

def move_forward_until_black(color_sensor):
    stabilize()
    while color_sensor.reflected_light_intensity > light_threshold:
        left_motor.on(speed)
        right_motor.on(speed)
    left_motor.off(brake=True)
    right_motor.off(brake=True)

def move_backward(distance_cm):
    stabilize()
    degrees = degrees_to_move(distance_cm)
    left_motor.on_for_degrees(-speed, degrees, brake=True, block=False)
    right_motor.on_for_degrees(-speed, degrees, brake=True, block=True)

    # Play repeating beep while moving
    while left_motor.is_running and right_motor.is_running:
        sound.beep(frequency=1000, duration=200)  # truck beep
        sleep(0.2)

    # Ensure motors are stopped
    left_motor.off(brake=True)
    right_motor.off(brake=True)


def move_backward_until_black(color_sensor, backward_speed=speed):
    """
    Move backward until the color sensor detects the black line.
    backward_speed: speed of the motors (positive value)
    """
    stabilize()

    # Move backward while sensor sees white
    while color_sensor.reflected_light_intensity > light_threshold:
        left_motor.on(-backward_speed)
        right_motor.on(-backward_speed)

    # Stop motors when line is detected
    left_motor.off(brake=True)
    right_motor.off(brake=True)


def follow_line_and_detect(side, stop_distance=security_distance):
    """
    Sigue la línea negra usando el sensor de luz.
    Se detiene automáticamente cuando el sensor ultrasónico detecta un objeto a `stop_distance` cm.

    side: 'left' o 'right' indica de qué lado estaba la línea al iniciar
    stop_distance: distancia en cm para detenerse antes de la pared
    """
    follow_speed = speed * 0.75  # velocidad más lenta al seguir la línea

    lost_counter = 0
    LOST_LIMIT = 100

    # Dirección de corrección según el lado inicial
    if side.lower() == 'left':
        correction_multiplier = -0.15  # girar ligeramente a la izquierda si se pierde la línea
    else:
        correction_multiplier = 0.15  # girar ligeramente a la derecha si se pierde la línea

    print("Starting to follow the line...")
    try:
        while True:
            light = color_sensor.reflected_light_intensity
            distance = ultrasonic_sensor.distance_centimeters  # distancia al obstáculo
            if distance <= stop_distance:
                print("Stop: se detiene para chutar a {:.1f} cm".format(distance))
                break  # detiene el loop si hay pared cerca

            if light < light_threshold:
                # sobre la línea → avanzar recto
                left_motor.on(follow_speed)
                right_motor.on(follow_speed)
                lost_counter = 0
            else:
                # perdio la linea
                lost_counter += 1

                # si perdio la linea mucho tiempo, recovery
                # RECOVERY MANOUVER
                if lost_counter > LOST_LIMIT:
                    print("Lost line! Starting recovery maneuver...")

                    # Stop motors
                    left_motor.off(brake=True)
                    right_motor.off(brake=True)
                    stabilize()

                    move_backward_until_black(color_sensor)
                    move_forward(wheel_to_sensor)

                    recovery_side = invert_side(side)
                    turn_until_black(color_sensor, direction=recovery_side)

                    lost_counter = 0

                    side = recovery_side
                    if side.lower() == 'left':
                        correction_multiplier = -0.15  # girar ligeramente a la izquierda si se pierde la línea
                    else:
                        correction_multiplier = 0.15  # girar ligeramente a la derecha si se pierde la línea

                # fuera de la línea → corregir hacia el lado correcto
                left_motor.on(follow_speed + follow_speed * correction_multiplier)
                right_motor.on(follow_speed - follow_speed * correction_multiplier)

            sleep(0.01)  # pequeña pausa para no saturar CPU
    finally:
        # Parar motores al salir del loop
        left_motor.off(brake=True)
        right_motor.off(brake=True)
        print("Line following stopped.")

def follow_line_x_distance(side, distance_cm):
    """
    Sigue la línea negra por 'distance_cm' centímetros usando el sensor de luz.
    Se detiene automáticamente al recorrer esa distancia.
    """

    stabilize()

    target_degrees = degrees_to_move(distance_cm)

    # Reset motor positions
    left_motor.position = 0
    right_motor.position = 0

    follow_speed = speed * 0.75

    # Dirección de corrección según el lado inicial
    if side.lower() == 'left':
        correction_multiplier = -0.15
    else:
        correction_multiplier = 0.15

    print("Following line for", distance_cm, "cm")

    try:
        while True:
            # Average traveled degrees
            traveled = (abs(left_motor.position) + abs(right_motor.position)) / 2

            if traveled >= target_degrees:
                print("Target distance reached")
                break

            light = color_sensor.reflected_light_intensity

            if light < light_threshold:
                # sobre la línea → avanzar recto
                left_motor.on(follow_speed)
                right_motor.on(follow_speed)
            else:
                # fuera de la línea → corregir
                left_motor.on(follow_speed + follow_speed * correction_multiplier)
                right_motor.on(follow_speed - follow_speed * correction_multiplier)

            sleep(0.01)

    finally:
        left_motor.off(brake=True)
        right_motor.off(brake=True)
        print("Line following stopped.")


# ---------------------------
# Giros
# ---------------------------
def half_turn(side):
    stabilize()
    wheel_degrees = degrees_to_turn(180)

    if side == "right":
        left_motor.on_for_degrees(-speed, wheel_degrees, brake=True, block=False)
        right_motor.on_for_degrees(speed, wheel_degrees, brake=True, block=True)
    else:
        left_motor.on_for_degrees(speed, wheel_degrees, brake=True, block=False)
        right_motor.on_for_degrees(-speed, wheel_degrees, brake=True, block=True)

def turn_x_degrees(degrees):
    stabilize()
    wheel_degrees = degrees_to_turn(degrees)

    left_motor.on_for_degrees(speed, wheel_degrees, brake=True, block=False)
    right_motor.on_for_degrees(-speed, wheel_degrees, brake=True, block=True)

def turn_in_place(degrees):
    stabilize()
    wheel_degrees = degrees_to_turn(degrees)

    left_motor.on_for_degrees(speed, wheel_degrees, brake=True, block=False)
    right_motor.on_for_degrees(-speed, wheel_degrees, brake=True, block=True)

def turn_and_detect(degrees):
    """
    Turn the robot in place by 'degrees' and return True if the color sensor
    detected black at any point during the turn, otherwise False.
    """
    stabilize()
    wheel_degrees = degrees_to_turn(degrees)

    # Start turning without blocking
    left_motor.on_for_degrees(speed, wheel_degrees, brake=True, block=False)
    right_motor.on_for_degrees(-speed, wheel_degrees, brake=True, block=False)

    light_level = 255

    # While the turn is happening, continuously check the sensor
    while left_motor.is_running or right_motor.is_running:
        if color_sensor.reflected_light_intensity < light_threshold:
            light_level = color_sensor.reflected_light_intensity
        sleep(0.01)  # small delay to reduce CPU usage

    # Stop motors to be safe
    left_motor.off(brake=True)
    right_motor.off(brake=True)

    return light_level

def turn_until_black(color_sensor, direction):
    """
    Gira el robot hasta que el color sensor detecte línea negra.

    direction: "right" o "left"
    speed: velocidad de giro
    threshold: intensidad de luz que define la línea
    """
    stabilize()
    if direction == "right":
        left_motor.on(speed)
        right_motor.on(-speed)
        while color_sensor.reflected_light_intensity > light_threshold:
            pass
    elif direction == "left":
        left_motor.on(-speed)
        right_motor.on(speed)
        while color_sensor.reflected_light_intensity > light_threshold:
            pass
    else:
        raise ValueError("direction must be 'right' or 'left'")

    # Parar motores al detectar línea
    left_motor.off(brake=True)
    right_motor.off(brake=True)

def main():
    # Sonido al iniciar
    wait_and_beep()

    # Avanzar hacia adelante hasta que el sensor de luz detecte la linea negra
    move_forward_until_black(color_sensor)

    # Ponerse sobre linea
    move_forward(wheel_to_sensor)

    # Determinar lado
    side = detect_line_side()
    print("Detected side:", side)
    wait_and_beep()
    if side == 'right':
        turn_until_black(color_sensor, direction="right")
    elif side == 'left':
        turn_until_black(color_sensor, direction="left")

    # Seguir la linea
    follow_line_and_detect(side)

    # Acercamiento
    follow_line_x_distance(side, approach_distance)

    # Disparar
    half_turn(side)
    shoot()

    # Atravesar porteria
    oposite_site = invert_side(side)

    half_turn(oposite_site)
    # avanzar el resto
    rest = security_distance - approach_distance
    move_forward(rest + 5)
    sound.beep()

if __name__ == "__main__":
    main()