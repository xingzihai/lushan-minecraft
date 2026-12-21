execute in minecraft:overworld run tp @s 161.125 1100.75 -4612.5 180 -4
tellraw @s ["",{"text":"茶庄门前　","color":"gold"},{"text":"返回选景","color":"aqua","clickEvent":{"action":"run_command","value":"/function lushan:tour"}}]
