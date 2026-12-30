# Exact graph schematic, PNG companion for convenient review. Not a game render.
Add-Type -AssemblyName System.Drawing
$root='E:\HOE_5\HOE_U\HOE\Saved'
$d=Get-Content "$root\Logs\Forgebox_26_PlayGraph_20261229.json" -Raw|ConvertFrom-Json
$b=[Drawing.Bitmap]::new(1600,900);$g=[Drawing.Graphics]::FromImage($b);$g.SmoothingMode=[Drawing.Drawing2D.SmoothingMode]::AntiAlias;$g.TextRenderingHint=[Drawing.Text.TextRenderingHint]::AntiAliasGridFit
function Color([string]$h){[Drawing.ColorTranslator]::FromHtml($h)}
function Brush([string]$h){[Drawing.SolidBrush]::new((Color $h))}
function Pen([string]$h,[float]$w){$p=[Drawing.Pen]::new((Color $h),$w);$p.LineJoin=[Drawing.Drawing2D.LineJoin]::Round;$p.StartCap=[Drawing.Drawing2D.LineCap]::Round;$p.EndCap=[Drawing.Drawing2D.LineCap]::Round;return $p}
function Text([string]$t,[float]$x,[float]$y,[float]$size,[string]$c,[bool]$bold=$false,[bool]$back=$false){$style=if($bold){[Drawing.FontStyle]::Bold}else{[Drawing.FontStyle]::Regular};$f=[Drawing.Font]::new('Arial',$size,$style,[Drawing.GraphicsUnit]::Pixel);$tb=Brush $c;if($back){$m=$g.MeasureString($t,$f);$bb=Brush '#1d2b2e';$g.FillRectangle($bb,$x-2,$y-1,$m.Width+4,$m.Height+2);$bb.Dispose()};$g.DrawString($t,$f,$tb,$x,$y);$tb.Dispose();$f.Dispose()}
$all=@($d.segments|ForEach-Object {$_.points|ForEach-Object {,$_.psobject.BaseObject}})
$minx=($all|ForEach-Object {$_[0]}|Measure-Object -Minimum).Minimum;$maxx=($all|ForEach-Object {$_[0]}|Measure-Object -Maximum).Maximum;$miny=($all|ForEach-Object {$_[1]}|Measure-Object -Minimum).Minimum;$maxy=($all|ForEach-Object {$_[1]}|Measure-Object -Maximum).Maximum
$scale=[Math]::Min(1380/($maxx-$minx),530/($maxy-$miny));$cx=($minx+$maxx)/2;$cy=($miny+$maxy)/2
function XY($point){[Drawing.PointF]::new([float](800+($point[0]-$cx)*$scale),[float](442-($point[1]-$cy)*$scale))}
$g.Clear((Color '#121e23'));$bb=Brush '#1d2b2e';$g.FillRectangle($bb,42,138,1516,600);$bb.Dispose();$p=Pen '#435b59' 2;$g.DrawRectangle($p,42,138,1516,600);$p.Dispose()
Text 'HOE · Узкоколейный испытательный полигон' 70 35 36 '#f1d5a5' $true
Text '21 сегмент · 3 стрелки · поворотный круг · две петли · тупик с 6 вагонами' 70 88 22 '#afc5c2'
foreach($s in $d.segments){$c=if($s.id -like '*LoopMain*'){'#e9a95c'}elseif($s.id -like '*LoopBranch*'){'#6ed0c3'}elseif($s.id -like '*SouthConnector*'){'#7ca9ec'}elseif($s.id -like '*StationSiding*'){'#c596e0'}else{'#d3d9d3'};[Drawing.PointF[]]$pts=@($s.points|ForEach-Object {XY $_});$p=Pen '#102024' 9;$g.DrawLines($p,$pts);$p.Dispose();$p=Pen $c 4.5;$g.DrawLines($p,$pts);$p.Dispose()}
[Drawing.PointF[]]$pts=@($d.road|ForEach-Object {XY $_});$p=Pen '#9f9590' 5;$p.DashStyle=[Drawing.Drawing2D.DashStyle]::Dash;$g.DrawLines($p,$pts);$p.Dispose()
$names=@{'Forgebox_Integrated_Turnout'=@('Стрелка №1',10,-43);'Forgebox_Play_WestTurnout'=@('Стрелка №2',-15,-43);'Forgebox_Play_SidingTurnout'=@('Стрелка тупика',10,15);'Forgebox_Integrated_Table'=@('Поворотный круг',18,-45);'Forgebox_Integrated_Lead'=@('Старт R479',10,13)}
foreach($o in $d.objects){$pt=XY $o.position;$x=$pt.X;$y=$pt.Y;if($o.label -like 'Forgebox_Play_Parked_*'){$br=Brush '#d5b3ec';$g.FillRectangle($br,$x-5,$y-4,10,8);$br.Dispose();continue};if($o.label -eq 'Forgebox_Integrated_Table'){$br=Brush '#1a292b';$g.FillEllipse($br,$x-18,$y-18,36,36);$br.Dispose();$p=Pen '#e9bb75' 4;$g.DrawEllipse($p,$x-18,$y-18,36,36);$p.Dispose()}elseif($o.label -eq 'Forgebox_Integrated_Lead'){$br=Brush '#e9bb75';$g.FillRectangle($br,$x-8,$y-6,16,12);$br.Dispose()}else{$br=Brush '#f2d4a0';$g.FillEllipse($br,$x-7,$y-7,14,14);$br.Dispose()};$n=$names[$o.label];Text $n[0] ($x+$n[1]) ($y+$n[2]) 18 '#f2e7d0' $false $true}
foreach($n in @(@('Северная петля',@(-56,51,0),'#6ed0c3'),@('Южная петля',@(15,-60,0),'#e9a95c'),@('Соединитель южного порта',@(10,-37,0),'#7ca9ec'),@('Тупик: шесть независимых вагонов',@(-135,-42,0),'#c596e0'),@('Мощёная дорога',@(0,31,0),'#b2a49b'))){$pt=XY $n[1];$f=[Drawing.Font]::new('Arial',19,[Drawing.FontStyle]::Bold,[Drawing.GraphicsUnit]::Pixel);$m=$g.MeasureString($n[0],$f);$f.Dispose();Text $n[0] ($pt.X-$m.Width/2) ($pt.Y-10) 19 $n[2] $true $true}
$p=Pen '#e4e6d9' 2;$g.DrawLine($p,76,775,76+50*$scale,775);$g.DrawLine($p,76,769,76,781);$g.DrawLine($p,76+50*$scale,769,76+50*$scale,781);$p.Dispose();Text '50 м · масштаб реальных координат' 76 788 18 '#d7e2db'
$x=445;foreach($n in @(@('#e9a95c','южная'),@('#6ed0c3','северная'),@('#7ca9ec','соединитель'),@('#c596e0','тупик'),@('#d3d9d3','общие рельсы'))){$p=Pen $n[0] 5;$g.DrawLine($p,$x,775,$x+26,775);$p.Dispose();Text $n[1] ($x+36) 762 18 '#d7e2db';$x+=205}
Text 'Граф выгружен непосредственно из сохранённого Forgebox_NarrowRailPlayTest. Схема не является рендером уровня.' 70 836 16 '#82999a'
$out="$root\Screenshots\WindowsEditor\Forgebox_26_PlayMap_Schematic.png";$b.Save($out,[Drawing.Imaging.ImageFormat]::Png);$g.Dispose();$b.Dispose();Get-Item $out|Select FullName,Length
