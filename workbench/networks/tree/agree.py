"""Shared checks: does the game agree with the compiled track?"""
import bench, game, autosignal, model
def agrees(T, name='agree#0'):
    game.clear(); o = game.build(T, name); G = model.Graph(T); g = game.governs(T, name); return o, game.agree(G, name), g
