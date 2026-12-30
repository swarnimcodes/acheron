#!/bin/sh
# The real-screen check of late drawing, against river. Run it from a text console and leave
# the keyboard and touchpad alone for about half an hour.
exec "$(dirname "$0")/run.py" --scene animate --scene loaded --scene video --scene input --repeats 5 \
	--config own-gl: --config own-late-off:ACHERON_LATE=off --config river:COMPOSITOR=river "$@"
