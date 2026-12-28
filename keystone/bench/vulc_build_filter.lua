-- what a hand sets on the hand at the units tap: take only processing units off the mixed belt
local e = game.planets.vulcanus.surface.find_entities_filtered{name = "fast-inserter", position = {148.5, 185.5}, radius = 0.4}[1]
if e then e.use_filters = true e.set_filter(1, "processing-unit") end
