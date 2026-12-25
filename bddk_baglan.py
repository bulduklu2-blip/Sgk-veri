"""BDDK sunucusu ara sertifikayi gondermiyor. Sertifikanin kendi AIA adresinden alinir,
sistemin guvendigi koklere karsi openssl ile dogrulanir ve ancak o zaman kullanilir."""
import subprocess,re,pathlib,certifi,urllib.request
def paket(host='www.bddk.org.tr'):
    q=lambda c,i=None:subprocess.run(c,input=i,capture_output=True)
    d=pathlib.Path('/tmp/bddk');d.mkdir(exist_ok=True)
    yap=q(['openssl','s_client','-connect',host+':443','-servername',host],b'').stdout
    pem=re.search(rb'-----BEGIN CERT.*?END CERTIFICATE-----',yap,re.S)[0]
    (d/'leaf.pem').write_bytes(pem);aralar=b'';sira=pem
    for _ in range(3):
        t=q(['openssl','x509','-noout','-text'],sira).stdout.decode(errors='ignore')
        m=re.search(r'CA Issuers - URI:(\S+)',t)
        if not m:break
        ham=urllib.request.urlopen(m[1],timeout=40).read()
        sira=ham if b'BEGIN CERT' in ham else q(['openssl','x509','-inform','DER'],ham).stdout
        if not sira:break
        aralar+=sira+b'\n';(d/'ara.pem').write_bytes(aralar)
        v=q(['openssl','verify','-CAfile',certifi.where(),'-untrusted',str(d/'ara.pem'),'-verify_hostname',host,str(d/'leaf.pem')])
        if v.returncode==0:
            (d/'paket.pem').write_bytes(pathlib.Path(certifi.where()).read_bytes()+b'\n'+aralar);return str(d/'paket.pem')
    raise RuntimeError('sertifika zinciri dogrulanamadi')
