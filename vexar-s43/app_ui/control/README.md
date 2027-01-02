# VEXAR Control: room and screens

- `room_r.py`: the meeting room in Blender (rectangular table, brand colours, logo, the locked track on the table). Writes the picture and `roomr.json`: the corners of every screen, the head positions and the logo.
- `room_empty.jpg`: that render, without characters. `faces/`: the twelve teammates, AI-made.
- `mk_ui.mjs`: the five screen designs with sample data. It needs `roomr.jpg` and `frontr.png` (room with characters and the layer in front of the screens), which show the owner and are not in the repository.
