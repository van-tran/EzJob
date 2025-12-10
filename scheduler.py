import datetime
import logging
import subprocess

# Configurable Night Mode Times (24h format)
START_HOUR = 22 # 10 PM
END_HOUR = 7    # 7 AM

def is_night_time():
    now = datetime.datetime.now().time()
    if START_HOUR < END_HOUR:
        return START_HOUR <= now.hour < END_HOUR
    else:
        # Crosses midnight (e.g., 22 to 7)
        return now.hour >= START_HOUR or now.hour < END_HOUR

def set_display_power(on):
    """
    Controls the Raspberry Pi display power using vcgencmd.
    Note: 'vcgencmd' is specific to Raspberry Pi OS.
    If testing on non-Pi, this will log a warning but not crash.
    """
    state = "1" if on else "0"
    try:
        # Check if vcgencmd exists
        subprocess.run(['vcgencmd', 'display_power', state], check=True, stdout=subprocess.DEVNULL)
        logging.info(f"Display power set to {'ON' if on else 'OFF'}")
    except FileNotFoundError:
        logging.warning("vcgencmd not found. Skipping display power control (not on Pi?).")
    except subprocess.CalledProcessError as e:
        logging.error(f"Failed to set display power: {e}")

class Scheduler:
    def __init__(self):
        self.night_mode_active = False

    def check(self):
        """
        Checks if the mode needs to change.
        Returns 'active' boolean.
        """
        currently_night = is_night_time()

        if currently_night and not self.night_mode_active:
            # Transition to night
            logging.info("Entering Night Mode")
            set_display_power(False)
            self.night_mode_active = True

        elif not currently_night and self.night_mode_active:
            # Transition to day
            logging.info("Exiting Night Mode")
            set_display_power(True)
            self.night_mode_active = False

        return self.night_mode_active
