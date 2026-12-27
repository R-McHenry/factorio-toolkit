helpers.write_file("rockets.txt", "done " .. ARGS.words[1] .. " at " .. string.format("%.2f", game.tick / 3600) .. "\n", true)
