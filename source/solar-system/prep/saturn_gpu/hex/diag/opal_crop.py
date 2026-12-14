import numpy as np, sys
from astropy.io import fits
from PIL import Image
O='/home/user/web_within_tmp/saturn/opal/'
F=['f395n','f502n','f631n','f763m']
lo0,lo1,la0,la1=250,320,58,78
x0,x1=int(lo0/0.2),int(lo1/0.2); y0,y1=int((90-la1)/0.2),int((90-la0)/0.2)
rows=[]
for ep in ['2026a','2026b']:
    tiles=[]
    for f in F:
        d=fits.getdata(O+'hlsp_opal_hst_wfc3-uvis_saturn-%s_%s_v1_globalmap.fits'%(ep,f)).astype(float)[y0:y1,x0:x1]
        ok=np.isfinite(d)&(d>0); v=np.where(ok,d,np.nan); lo,hi=np.nanpercentile(v,[1,99.5])
        t=np.clip((np.nan_to_num(v,nan=lo)-lo)/(hi-lo),0,1); t[~ok]=0
        tiles.append((t*255).astype(np.uint8))
    rows.append(np.concatenate([np.pad(t,((2,2),(2,2)),constant_values=255) for t in tiles],1))
im=np.concatenate(rows,0); Image.fromarray(im).resize((im.shape[1]*3,im.shape[0]*3),Image.NEAREST).save('diag/opal_crop.png'); print(im.shape)
h=fits.getheader(O+'hlsp_opal_hst_wfc3-uvis_saturn-2026a_f631n_v1_globalmap.fits')
print({k:h[k] for k in list(h.keys())[:60] if k and k not in ('COMMENT','HISTORY')})
