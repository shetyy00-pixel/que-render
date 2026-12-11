import re
U=['cero','uno','dos','tres','cuatro','cinco','seis','siete','ocho','nueve','diez','once','doce','trece','catorce','quince','dieciséis','diecisiete','dieciocho','diecinueve','veinte','veintiuno','veintidós','veintitrés','veinticuatro','veinticinco','veintiséis','veintisiete','veintiocho','veintinueve']
D={3:'treinta',4:'cuarenta',5:'cincuenta',6:'sesenta',7:'setenta',8:'ochenta',9:'noventa'}
C={1:'ciento',2:'doscientos',3:'trescientos',4:'cuatrocientos',5:'quinientos',6:'seiscientos',7:'setecientos',8:'ochocientos',9:'novecientos'}
def n2w(n):
    if n<30: return U[n]
    if n<100:
        d,u=divmod(n,10); return D[d]+('' if u==0 else ' y '+U[u])
    if n<1000:
        c,r=divmod(n,100)
        if n==100: return 'cien'
        return C[c]+('' if r==0 else ' '+n2w(r))
    if n<1_000_000:
        m,r=divmod(n,1000)
        pre='mil' if m==1 else n2w(m).replace('uno','un').replace('veintiún','veintiún')+' mil'
        if m%10==1 and m!=11 and m>1: pre=pre.replace('uno mil','un mil')
        return pre+('' if r==0 else ' '+n2w(r))
    m,r=divmod(n,1_000_000)
    pre='un millón' if m==1 else n2w(m).replace('uno','un')+' millones'
    return pre+('' if r==0 else ' '+n2w(r))
def say(text):
    def dec(mo):
        a,b=mo.group(1),mo.group(2)
        return n2w(int(a))+' coma '+n2w(int(b))
    s=re.sub(r'(\d+),(\d+)',dec,text)
    s=re.sub(r'\d{1,3}(?:\.\d{3})+|\d+',lambda mo:n2w(int(mo.group(0).replace('.',''))),s)
    s=re.sub(r'\buno (KFC|millón)',r'un \1',s)
    s=s.replace('uno cada','uno cada')
    return s
if __name__=='__main__':
    for t in ['307 KFC','160.000','1.187','14.307','1,2 millones','3,5 millones','1965','2026','21','31','251.000','41','100.000','1 KFC']: print(t,'->',say(t))
