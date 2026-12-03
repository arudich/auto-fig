Show why a corrected figure took as long as the first one, and what changes when the drawing model may edit.

A drawing model writes a program that draws a figure. A machine check finds defects in the picture, and the model is asked to correct them. Measured on 335 corrections by one model: the time of a reply in seconds is 1.9 + output tokens / 50. The model starts to write after about 4 s; the rest of the time is writing.

Medians, fourteen figures, two tries each:
- The model writes the whole figure again: 1,924 output tokens, 40.1 s. The check no longer flags 35 of 36 places.
- The model edits the displayed program: 237 output tokens, 6.3 s. The check no longer flags 36 of 36 places.

Medians, eight figures whose defect was a headline that was too long:
- The edit command had no headline field, so the model wrote the whole figure again: 1,020 output tokens, 21.8 s.
- The edit command has a headline field: 200 output tokens, 5.2 s.

Make the reader see that the time follows the amount the model writes, and that an edit fixes the flagged places as often as a whole new figure.
