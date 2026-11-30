# Photo slots

Any photo fits a slot, portrait or landscape. The slot sets the frame, and the athlete picks the crop from three options (`crops.py`). "Min" is twice the slot's export size, which leaves room to move the crop; a smaller photo still works but can look soft.

| Slot | What to shoot | ridge | coast | topo |
|---|---|---|---|---|
| `hook` | You, full body, mid-action, nothing overlapping you. Cut out with `cutout.py` | cut-out, any shape, ≥ 1,400 px tall | cut-out; a photo cut at the legs sits on the slide's bottom edge | — (the hook is the heatmap) |
| `s1`–`s3` | Your top three sports, mid-action | 3:4 · min 840 × 1,120 | 3:4 · min 880 × 1,170 | 3:4 · min 840 × 1,120 |
| `added` | Something new this year | — | 1:1 · min 800 × 800 | — |
| `end` | Your finish line: a race, a summit, the last day | 3:4 | 1:1 | 3:4 |

- **Story (9:16):** each slot gets a taller frame and a crop of its own. That's coming with the Story format.
- **Credit:** `"credit": "Photo: Name"` in `photos.json` prints small in the corner of the slot.
- **Cut-outs:** the line weaves behind the person and over their feet. A plain background cuts out cleanly.
