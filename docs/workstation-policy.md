# Workstation CPU policy
Use recover-multi --until-reserve --cpu-policy workstation. CPU PSI 50–80 limits pacing to 1 MiB/s; at 80 stop; resume below 70. Existing memory and IO thresholds remain. Experimental, not production validated.
