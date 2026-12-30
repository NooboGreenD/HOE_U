exec((__import__('pathlib').Path(__file__).parent/'maps.py').read_text(encoding='utf-8-sig').split('rg=np.random.default_rng')[0])
n=512
y,x=np.indices((n,n),dtype='float32')/n;rg=np.random.default_rng(42)
g=noise(12);h=noise(64);t=noise(168)
alpha=x*0
for j in range(25):
 length=rg.uniform(.17,.95)
 center=rg.normal(.50,.091)+np.sin(y*12+j)*.01+.003*g+.002*h
 alpha+=np.exp(-((x-center)/rg.uniform(.006,.041))**2)*np.clip(1-y/length,0,1)**.6*rg.uniform(.17,.59)
alpha=np.clip(alpha*(1+.2*h+.35*t)*.72,0,.68)*np.clip(y*58,0,1)*np.clip((.47-abs(x-.5))*20,0,1)
png('Runoff_Opacity',np.stack([alpha]*3,2))
