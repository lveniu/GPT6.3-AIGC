local sprite=Sprite(800,600,ColorMode.RGB)
local names={'Cliffs','Meadow','Shadows','Grove','Cottage','Mill and farm','Garden details'}
for index,name in ipairs(names) do
  local layer=index==1 and sprite.layers[1] or sprite:newLayer()
  layer.name=name
  local bitmap=Image{fromFile=app.params.folder..'/'..name..'.png'}
  if index==1 then sprite.cels[1].image=bitmap else sprite:newCel(layer,1,bitmap,Point(0,0)) end
end
sprite:saveAs(app.params.output)
