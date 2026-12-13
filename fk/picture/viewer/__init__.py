"""The viewer: a private game that draws layouts (V2).

It shows no window and talks to no account or outside service. It holds only the layout being
drawn; it never reads or writes a real game, and nothing in it is kept except the image.

- ``viewer``  start the client, send one picture's Lua, take the screenshot, clear
- ``server``  the viewer kept running between pictures, on a local port
- ``pdb``     the game's symbols, for the calls the viewer makes into the client
- ``lua/``    ground, build, paint, state, clear
"""
# TEST: V2 after a picture the viewer's surface holds nothing of the layout
