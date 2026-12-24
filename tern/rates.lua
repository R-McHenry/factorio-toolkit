-- made and used a minute over the last ten minutes (statistics), for the items named
local f=game.forces.player.get_item_production_statistics('nauvis') local P=defines.flow_precision_index.ten_minutes if ARGS.words[1]=='1' then P=defines.flow_precision_index.one_minute end
for i=2,#ARGS.words do local n=ARGS.words[i] rcon.print(string.format('%-28s made %7.1f used %7.1f  all %d',n,f.get_flow_count{name=n,category='input',precision_index=P,count=false},f.get_flow_count{name=n,category='output',precision_index=P,count=false},f.get_input_count(n))) end
