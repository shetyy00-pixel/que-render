H=lambda m,h: m*12/(52*h)
FX={'USD':1,'DOP':61.408053,'TTD':6.787885,'SRD':37.290963,'PYG':6359.694423,'EUR':0.87439,'GEL':2.58919,'BND':1.295631,'FJD':2.311474,'WST':2.812767,'MAD':10.179732,'MUR':46.802557,'BSD':1,'CHF':0.80735}
U={'GTM':4.462,'HND':5.192,'NIC':5.106,'CRI':6.996,'USA':6.22,'BRA':4.705,'ARG':5.906,'COL':8.003,'PER':4.992,'HUN':5.298,'ROU':4.005,'AZE':4.265,'TUR':6.911,'MYS':3.568,'SGP':5.775,'NZL':5.136,'EGY':2.870,'JOR':3.526,'ZAF':3.485}
avg=lambda *k: sum(U[x] for x in k)/len(k)
# iso: (cur, salario/h, nota salario, precio BM local, nota precio, tipo)
R={
'SLV':('USD',H(408.80,44),'mínimo 408,80 $/mes',avg('GTM','HND'),'media de Guatemala y Honduras'),
'PAN':('USD',3.13,'mínimo 3,13 $/h (región 1)',avg('CRI'),'precio de Costa Rica'),
'DOM':('DOP',H(16993.2,44),'mínimo 16.993 RD$/mes',avg('GTM','HND','NIC','CRI'),'media de Centroamérica'),
'BHS':('BSD',260/40,'mínimo 260 B$/semana',avg('USA'),'precio de EE. UU.'),
'TTO':('TTD',20.50,'mínimo 20,50 TT$/h',avg('GTM','HND','NIC','CRI'),'media de Centroamérica'),
'SUR':('SRD',61.25,'mínimo 61,25 SRD/h (jul. 2026)',avg('BRA'),'precio de Brasil'),
'ECU':('USD',H(482,40),'mínimo 482 $/mes',avg('COL','PER'),'media de Colombia y Perú'),
'PRY':('PYG',H(3044000,48),'mínimo 3.044.000 ₲/mes',avg('BRA','ARG'),'media de Brasil y Argentina'),
'SRB':('EUR',H(743,40),'mínimo 743 €/mes (en dinares)',avg('HUN','ROU'),'media de Hungría y Rumanía'),
'GEO':('GEL',H(20,40),'mínimo legal 20 GEL/mes (de 1999)',avg('AZE','TUR'),'media de Azerbaiyán y Turquía'),
'BRN':('BND',H(1500,44),'mínimo sectorial 1.500 B$/mes',avg('MYS','SGP'),'media de Malasia y Singapur'),
'FJI':('FJD',5.00,'mínimo 5 FJ$/h',avg('NZL'),'precio de Nueva Zelanda'),
'WSM':('WST',5.24,'mínimo 5,24 WS$/h (jul. 2026)',avg('NZL'),'precio de Nueva Zelanda'),
'MAR':('MAD',H(3422.72,44),'mínimo 3.422,72 MAD/mes',avg('EGY','JOR'),'media de Egipto y Jordania'),
'MUS':('MUR',H(17110,45),'mínimo 17.110 MUR/mes',avg('ZAF'),'precio de Sudáfrica'),
'AND':('EUR',9.05,'mínimo 9,05 €/h (jul. 2026)',None,'precio de la zona euro'),
'MCO':('EUR',11.88*1.05,'SMIC monegasco 11,88 €/h + 5 % obligatorio',None,'precio de la zona euro'),
'LIE':('CHF',H(3713,42),'sin mínimo: convenio suizo de hostelería',None,'precio de Suiza'),
}
LOCAL={'AND':6.19,'MCO':6.19,'LIE':7.30}
OUT={}
for a,(c,w,nw,pu,npc) in R.items():
    bm = LOCAL[a] if a in LOCAL else pu*FX[c]
    OUT[a]=dict(cur=c,salario_h=w,bigmac_local=bm,nota=nw,nota_precio=npc,horas=bm/w)
if __name__=='__main__':
    for a,x in sorted(OUT.items(), key=lambda kv: kv[1]['horas']): print(a, x['cur'], round(x['salario_h'],2), round(x['bigmac_local'],2), round(x['horas']*60,1),'min', x['nota_precio'])
