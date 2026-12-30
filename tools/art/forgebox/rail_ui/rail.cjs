const {createCanvas,loadImage,Path2D}=require('@napi-rs/canvas'),fs=require('fs')
let c,g,cab,yard
const gold='#ecc98e',dim='#c5b99f',ink='#101717',milk='#fff2d6',teal='#73e2d0',red='#ff9872',amber='#ffbf68',edge='#8b7651',tau=Math.PI*2
function init(w=1920,h=1080){c=createCanvas(w,h);g=c.getContext('2d')}
function save(n){fs.writeFileSync(n+'.png',c.toBuffer('image/png'))}
function at(x,y,f,r=0){g.save();g.translate(x,y);g.rotate(r);f();g.restore()}
function path(p,b,s,w=1){if(b){g.fillStyle=b;g.fill(p)}if(s){g.lineWidth=w;g.strokeStyle=s;g.stroke(p)}}
function line(x,y,X,Y,s=edge,w=1){let p=new Path2D;p.moveTo(x,y);p.lineTo(X,Y);path(p,null,s,w)}
function disc(x,y,r,b,s,w=1){let p=new Path2D;p.arc(x,y,r,0,tau);path(p,b,s,w)}
function rect(x,y,w,h,b,s,r=0,l=1){let p=new Path2D;p.roundRect(x,y,w,h,r);path(p,b,s,l)}
function grad(y,h,cols){let a=g.createLinearGradient(0,y,0,y+h);cols.forEach((v,i)=>a.addColorStop(i/(cols.length-1),v));return a}
function brass(y,h){return grad(y,h,['#ffe5ab','#b68449','#654329','#c69657','#755339'])}
function txt(str,x,y,size=22,col=milk,align='left',font='Segoe UI',weight=600){g.fillStyle=col;g.textAlign=align;g.textBaseline='middle';g.font=weight+' '+size+'px "'+font+'"';g.fillText(str,x,y)}
function center(s,x,y,size,color){txt(s,x,y,size,color,'center')}
function plate(w,h){let poly=new Path2D('M15 0H'+(w-15)+'L'+w+' 15V'+(h-15)+'L'+(w-15)+' '+h+'H15L0 '+(h-15)+'V15Z')
path(poly,grad(0,h,['#303532','#172120','#0e1516']),brass(0,h),4)
rect(7,7,w-14,h-14,null,'#86734d',10);let seed=483;function rand(){seed=seed*16807%2147483647;return seed/2147483647};for(let i=0;i<w*h/15;i++){g.fillStyle=i%2?'#ffffff0d':'#00000018';g.fillRect(10+rand()*(w-20),10+rand()*(h-20),rand()*2.2,1)}
for(let x of [17,w-17])for(let y of [17,h-17]){disc(x,y,5,brass(y-5,10),'#0a0c0b',2);line(x-2,y+2,x+2,y-2,ink,1.3)}}
function key(x,y,k,w=36){rect(x,y-17,w,35,'#0a1010','#9b895f',6,1.5);line(x+6,y+14,x+w-6,y+14,'#5e533e');center(k,x+w/2,y-1,18,gold)}
const icons={lamp:'M6 9H26L23 13V24L26 28H6L9 24V13ZM10 8L12 4H20L22 8M14 21L16 15L18 21Z',horn:'M3 16H11L23 8V26L11 20H3ZM27 12Q31 17 27 22M8 21L11 27H15L13 22',brake:'M7 5Q-2 16 7 27M25 5Q34 16 25 27M16 11V17M16 20V22M16 6A10 10 0 1 1 15.99 6',forward:'M16 29V4M5 15L16 4L27 15',lock:'M6 13H26V28H6ZM10 13V9A6 6 0 0 1 22 9V13M16 19V23',spin:'M26 12A11 11 0 1 0 26 21M26 4V12H18',alert:'M16 3L30 28H2ZM16 12V19M16 22V24',check:'M4 17L12 25L28 7'}
function icon(k,x=0,y=0,col=gold){at(x,y,()=>{g.lineCap='round';g.lineJoin='round';path(new Path2D(icons[k]),null,col,2.4)})}
function background(im){let s=Math.max(1920/im.width,1080/im.height);g.drawImage(im,(1920-im.width*s)/2,(1080-im.height*s)/2,im.width*s,im.height*s)}
function gauge(){disc(0,0,124,brass(-124,248),'#120f0a',4);disc(0,0,115,grad(-115,230,['#233132','#0a1113']),'#ffe0a2',2);disc(0,0,109,null,edge)
for(let i=0;i<=45;i++)at(0,0,()=>line(0,-104,0,i%5?-97:-89,i>=41?red:gold,i%5?1.6:3),(-135+6*i)*Math.PI/180)}
function needle(){path(new Path2D('M-4 17L-2 -39L0 -61L2 -39L4 17Z'),teal);disc(0,0,10,brass(-10,20),ink,2)}
function power(n){for(let i=0;i<4;i++){rect(i*46,0,39,12,i<n?teal:'#283332',i<n?teal:'#55635d',2)}}
function hudA(){at(1480,920,()=>{plate(388,106);key(25,33,'B');icon('brake',70,17);txt('Тормоз',111,32,19);key(218,33,'V');txt('Камера',267,32,19);key(25,75,'Пробел',78);txt('Свисток',111,75,19);key(218,75,'L');icon('lamp',260,59,teal);txt('Фонарь',295,75,18,teal)})
at(173,902,()=>{at(58,-67,()=>{plate(307,151);txt('ТЯГА',73,35,17,dim);txt('III / IV',272,34,21,gold,'right');at(74,57,()=>power(3));key(71,107,'W');center('+',117,107,18);key(132,107,'S');center('−',178,107,18);key(194,107,'E');txt('Выйти',235,107,16)})
gauge();for(let i=0;i<=45;i+=5){let a=(-135+i*6)*Math.PI/180;center(i,74*Math.sin(a),-74*Math.cos(a),16,milk)}
at(0,0,needle,9*Math.PI/180);center('24',0,37,43);center('км/ч',0,66,16,dim);center('▲ ВПЕРЁД',0,89,13,teal)})}
function hudB(){at(326,927,()=>{plate(1268,101)
txt('24',37,38,53);txt('км/ч',102,44,19,dim)
for(let i=0;i<=45;i++)line(31+2.7*i,82,31+2.7*i,i%5?78:73,i<=24?teal:edge,1.6)
txt('0',30,63,12,dim);txt('45',153,63,12,dim,'right');line(176,19,176,82);key(199,36,'W');txt('+',242,36);key(271,36,'S');txt('−',313,36);txt('III / IV',396,36,19,gold,'right');at(204,66,()=>power(3))
line(420,20,420,81);icon('forward',435,34,teal);txt('Вперёд',475,50,20,teal);line(553,20,553,81);key(571,30,'V');txt('Камера',617,30,18);key(571,71,'E');txt('Выйти',617,71,18);for(let [x,k,id,label,col] of [[704,'B','brake','Тормоз',milk],[881,'Пробел','horn','Свисток',milk],[1084,'L','lamp','Фонарь',teal]]){
line(x,20,x,81);let w=k.length>1?84:36;key(x+12,50,k,w);if(id!='horn')icon(id,x+18+w,34,col);txt(label,x+(id=='horn'?23:55)+w,50,19,col)}
})}
function renderHUD(){for(let [n,fn] of [['A',hudA],['B',hudB]]){init();fn();save('HUD_'+n+'_overlay');init();background(cab);fn();save('HUD_'+n)}}
async function main(){cab=await loadImage('cab.png');yard=await loadImage('../../../../docs/assets/references/hoe-forgebox-07-turntable-console.png');renderHUD();if(!process.argv.includes('--hud-only'))extra()}


function bed(r){
disc(0,0,r+7,brass(-r,r*2),ink,2);disc(0,0,r,'#10191a','#b8945e',2)
for(let i=0;i<72;i++)at(0,0,()=>line(0,-r+4,0,-r+(i%6?10:17),i%6?'#6c6857':gold,i%6?1:2),tau*i/72)
disc(0,0,r-24,'#162123','#73634a',1)
for(let i=0;i<12;i++)at(0,0,()=>{line(0,-r+25,0,-34,'#304040');disc(0,-r+31,3,'#6f6956')},tau*(i+.5)/12)
disc(0,0,35,'#0d1516',edge,2)}
function deck(r){rect(-30,-r+10,60,2*r-20,grad(-r,2*r,['#66472c','#c0965c','#614833']),gold,5)
for(let i=-r+18;i<r-10;i+=12)line(-28,i,28,i,'#493626',3)
for(let s of [-1,1])line(s*16,-r+11,s*16,r-11,'#eddcb6',4)
rect(-22,-59,44,114,'#13282a',teal,8,2);disc(0,-31,13,'#0c1617',gold,2);line(0,-13,0,15,teal,3);rect(-15,23,30,22,'#345552',gold,3)
path(new Path2D('M0 -103L-19 -72L0 -79L19 -72Z'),teal,ink,2)}
function port(active,col){disc(0,0,27,active?'#142d2d':'#111919',col,active?3:1.6)}
function diagram(N,rot,sel,blocked){
let r=149
for(let i=0;i<N;i++)at(0,0,()=>{let s=i==rot?teal:i==sel?amber:edge;for(let j of [-15,15])line(j,-210,j,-145,s,3)
for(let j=-202;j<-154;j+=10)line(-19,j,19,j,s,2)},i*tau/N)
bed(r)
at(0,0,()=>deck(r),rot*tau/N)
for(let i=0;i<N;i++){
let a=tau*i/N,x=225*Math.sin(a),y=-225*Math.cos(a),col=i==rot?teal:i==sel?amber:dim
at(x,y,()=>{port(i==sel||i==rot,col);center(i+1,0,-1,25,col)})}
if(blocked){disc(0,0,38,'#441f1a',red,2);icon('alert',-16,-16,red)}}
function button(w,kind){let col=kind==1?teal:kind==2?'#576361':edge;rect(0,0,w,64,kind==1?'#193a39':'#101718',col,7,2);line(10,4,w-10,4,kind==1?'#396561':'#323730')}
function action(x,y,k,t,w,kind){at(x,y,()=>{button(w,kind);key(18,32,k,k=='Enter'?70:51);center(t,w/2+32,31,21,kind==2?'#81908b':kind==1?teal:milk)})}
function turnA(state){
const moving=state==1,fixed=state==2,bad=state==3,disable=!!state,sel=1,now=moving?.53:fixed?1:0
let col=bad?red:moving?amber:teal
at(762,118,()=>{plate(1078,844)
txt('Поворотный круг',50,64,39,milk,'left','Georgia');txt('УЗКОКОЛЕЙКА    /    4 ВЫХОДА',1026,65,17,gold,'right');line(42,112,1036,112)
at(308,405,()=>diagram(4,now,sel,bad))
line(592,152,592,665,'#64583e')
txt('НАПРАВЛЕНИЕ ЛОКОМОТИВА',637,169,17,dim)
txt(moving?'48° из 90°':fixed?'Путь 2':'Путь 1',637,219,38,teal)
txt('ВЫБРАННЫЙ ВЫХОД',637,293,17,dim)
txt('Путь 2',637,340,38,fixed?teal:amber)
for(let i=0;i<4;i++){let x=638+i*99;rect(x,393,82,60,i==sel?(fixed?'#163331':'#392e20'):'#0e1717',i==sel?(fixed?teal:amber):edge,6,2);center(i+1,x+41,423,25,i==sel?(fixed?teal:amber):milk)}
line(638,498,1024,498,'#64583e')
icon(bad?'alert':moving?'spin':'lock',637,534,col)
txt(['Круг зафиксирован','Вращение','Круг зафиксирован','Поворот заблокирован'][state],682,550,25,col)
txt(['Упоры поднимутся до пуска','Упоры подняты. Ждите фиксации','Упоры опущены. Выезд разрешён','Вагонетка на границе круга'][state],638,605,20,dim)
if(moving){rect(638,645,381,7,'#3b4542');rect(638,645,202,7,amber)}
center('▲  Направление локомотива',306,685,18,teal)
line(42,720,1036,720)
if(!disable){key(51,780,'←');key(96,780,'→');txt('Выбрать выход',148,779,21)}
else txt(['','Поворот уже начался','Можно вернуться в кабину','Освободите габарит круга'][state], 50,779,21,col)
action(536,748,'Esc',state?'Закрыть':'Отмена',213,0)
action(768,748,'Enter','Применить',257,disable?2:1)
})}

function turnB(){
at(1216,57,()=>{plate(633,966);txt('Поворотный круг',40,60,33,milk,'left','Georgia');icon('lock',554,42,teal);line(35,104,598,104)
at(316,382,()=>diagram(6,0,2,false))
center('▲  Направление локомотива',316,658,18,teal)
line(38,696,595,696)
txt('Путь 1',48,742,31,teal);center('→',186,741,30,dim);txt('Путь 3',239,742,31,amber);txt('Зафиксирован',582,742,20,teal,'right')
key(48,812,'←');key(94,812,'→');txt('Выбрать выход',151,812,21)
action(44,865,'Esc','Отмена',230,0);action(293,865,'Enter','Применить',295,1)})}
function extra(){
for(let [n,func] of [['Console_A',()=>turnA(0)],['Console_B',turnB],['Rotating',()=>turnA(1)],['Locked',()=>turnA(2)],['Blocked',()=>turnA(3)]]){
 init();func();save(n+'_overlay');init();background(yard);rect(0,0,1920,1080,'#07131468');func();save(n)}
fs.mkdirSync('UMG',{recursive:true})
let list={}
function asset(n,w,h,f,x=0,y=0){init(w*2,h*2);g.scale(2,2);at(x,y,f);save('UMG/'+n);list[n]=[w,h]}
for(let [n,w,h] of [['power_plate',307,151],['controls',388,106],['band',1268,101],['console_A',1078,844],['console_B',633,966]])asset(n,w+6,h+6,()=>plate(w,h),3,3)
asset('speed_dial',256,256,gauge,128,128);asset('needle',200,200,needle,100,100)
asset('bearing',320,320,()=>bed(149),160,160);asset('platform',320,320,()=>deck(149),160,160)
for(let k in icons)asset(k,36,36,()=>icon(k,0,0,'#ffffff'),2,2)
for(let [k,col] of [['active',teal],['target',amber],['idle',dim]])asset('port_'+k,62,62,()=>port(k!='idle',col),31,31)
for(let i=0;i<3;i++)asset(['button','button_ready','button_disabled'][i],268,68,()=>button(264,i),2,2)
for(let [k,col] of [['on',teal],['off','#344545']])asset('power_'+k,42,16,()=>rect(1,2,39,12,col,null,2))
asset('keycap',40,40,()=>key(2,20,''));asset('track',44,68,()=>{for(let x of [7,37])line(x,0,x,68,'#ffffff',3);for(let y=4;y<68;y+=10)line(3,y,41,y,'#ffffff',2)})
fs.writeFileSync('UMG/sizes.json',JSON.stringify(list,null,2))
}
main().catch(e=>{console.error(e);process.exit(1)})


