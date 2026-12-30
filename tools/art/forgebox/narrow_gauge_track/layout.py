R=50.;A=.16;H=.0354;O1=1.;heel=5.5;tip=1.28;span=.97;throw=.164;end=22.
def outer(s,x,q=0):
 r=R-s*.425-q
 if x<=O1:return (x,s*.425+q,0)
 t=asin(min(sin(A),(x-O1)/r))
 return x,R-r*cos(t)+(x-O1-r*sin(t))*tan(t),t
def main(s,x):return x,s*.425,0
def center(x):return outer(0,x)
cross=O1+(R+.425)*sin(A)+(.425-R+(R+.425)*cos(A))/tan(A)

