-- iron by what it went into: production counts times plates each
local s=game.surfaces[1] local f=game.forces.player.get_item_production_statistics(s).input_counts
local memo={} local function fe(n,d) if n=='iron-plate' then return 1 end if n=='steel-plate' then return 5 end if d>6 then return 0 end if memo[n] then return memo[n] end local r=prototypes.recipe[n] if not r or #r.products==0 then return 0 end local t=0 for _,i in pairs(r.ingredients) do if i.type=='item' then t=t+i.amount*fe(i.name,d+1) end end memo[n]=t/(r.products[1].amount or 1) return memo[n] end
local o={} local INT={['iron-gear-wheel']=1,['electronic-circuit']=1,['pipe']=1,['iron-stick']=1,['steel-plate']=1,['engine-unit']=1,['advanced-circuit']=1}
for n,c in pairs(f) do local v=fe(n,0)*c if v>60 and n~='iron-plate' then o[#o+1]={v,n..(INT[n] and '*' or '')..' '..c..' = '..math.floor(v)} end end table.sort(o,function(a,b) return a[1]>b[1] end) local t={} for _,x in ipairs(o) do t[#t+1]=x[2] end rcon.print(table.concat(t,'; '))
local n=s.find_logistic_network_by_position({8,8},'player') local h=0 for _,i in pairs(n.get_contents()) do h=h+fe(i.name,0)*i.count end rcon.print('in the chests: '..math.floor(h))
