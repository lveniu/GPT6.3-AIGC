local sprite=Sprite(352,176,ColorMode.RGB)
local whale=Image{fromFile=app.params.folder..'/whale.png'}
local actor=Image{fromFile=app.params.folder..'/stride.png'}
local body=sprite.layers[1]
body.name='Sky whale'
local cat=sprite:newLayer()
cat.name='Ginger'
local farmer=sprite:newLayer()
farmer.name='Gardener'
for index=1,16 do
  local frame=index==1 and sprite.frames[1] or sprite:newEmptyFrame()
  frame.duration=0.125
  local time=(index-1)*math.pi/8
  local cel=Image(352,176,ColorMode.RGB)
  for column=0,327,3 do
    local lift=math.floor(0.5+math.max(0,(column-145)/185)^1.6*math.sin(time-column*.013)*12+math.sin(time)*3)
    cel:drawImage(Image(whale,Rectangle(column,0,3,148)),Point(column+10,10+lift))
  end
  if index==1 then body:cel(1).image=cel else sprite:newCel(body,frame,cel,Point(0,0)) end
  sprite:newCel(cat,frame,Image(actor,Rectangle(((index-1)%8)*48,48,48,48)),Point(278,127))
  sprite:newCel(farmer,frame,Image(actor,Rectangle(((index-1)%8)*48,0,48,48)),Point(235,125))
end
sprite:saveAs(app.params.output)
