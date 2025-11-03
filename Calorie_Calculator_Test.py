import time
import math

GRAVITY = 9.81  # m/s²
DISTANCE_INTERVAL = 1.0  # meters between logs


# Initial setup
total_distance = 0.0
next_distance_target = DISTANCE_INTERVAL

# Record the time at the moment the program starts
start_time = time.ticks_ms()
last_time = start_time

print("Starting distance tracking...\n")
def velocity_output(ax,ay,az):
    global last_time
    global start_time
    global next_distance_target
    global DISTANCE_INTERVAL
    global GRAVITY
    global total_distance

    # Convert to m/s²
    ax_m = ax * GRAVITY
    ay_m = ay * GRAVITY
    az_m = az * GRAVITY

    # Total acceleration
    a_total = math.sqrt(ax_m**2 + ay_m**2 + az_m**2)

    # Time delta
    current_time = time.ticks_ms()
    dt_ms = time.ticks_diff(current_time, last_time)
    dt = dt_ms / 1000.0
    last_time = current_time

    # Estimate distance
    distance_delta = a_total * (dt ** 2)
    total_distance += distance_delta

    # If we’ve passed the next interval
    if total_distance >= next_distance_target:
        elapsed_time_ms = time.ticks_diff(current_time, start_time)
        elapsed_time_s = elapsed_time_ms / 1000.0
        print("Acceleratio",a_total)
        print("Reached {:.1f} m at {:.2f} seconds".format(next_distance_target, elapsed_time_s))
        next_distance_target += DISTANCE_INTERVAL

    time.sleep(0.1)
