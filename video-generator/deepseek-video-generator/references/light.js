function lightMatch(){
 room(0)
 table(486)
 const X=646, Y=503, size=1.86
 const wickX=X+3*size, wickY=Y-61*size
 const arrive=go(.05,.43), leave=go(.60,.91), lit=go(.43,.54)
 // 没有点燃时也能看见灯座。点燃后整体亮起。
 at(X,Y,size,()=>{
   R(-33,-10,66,12,6,'#38303a')
   R(-11,-48,22,41,7,'#744230')
   O(0,-40,38,17,'#663732')
   O(0,-47,40,10,'#c27b3f')
   O(0,-47,33,7,'#573037')
   L('#241b22',6,0,-46,3,-61)
 })
 B(0,0,1280,720,'rgba(4,10,32,'+(.72-.52*lit)+')')
 const tipX=wickX-500*(1-arrive+leave)
 const tipY=wickY-86*(1-arrive)+92*leave
 L('#ce9257',10,tipX-148,tipY+35,tipX,tipY)
 sleeve(tipX-206,tipY+43,-.12,1.25,0)
 alpha(1-go(.60,.84),()=>flame(tipX,tipY,.57))
 alpha(lit,()=>lamp(X,Y,size))
 glow(wickX,wickY,422,'#ffad4b31')
 motes(25,lit)
}
