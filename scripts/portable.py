"""Create a portable HTML with CSP hashes for the exact embedded scripts."""
import base64, hashlib, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
def read(name):
    return (root/name).read_text(encoding='utf8')
html=read('index.html').replace('<link rel="stylesheet" href="style.css">','<style>'+read('style.css')+'</style>')
hashes=[]
body=''
for name in ['data/snapshot.js','app.js','map.js']:
    code=read(name)
    if name=='data/snapshot.js':
        code=code.replace('<',r'\u003c')
    if '</script' in code.lower():
        raise ValueError('Unexpected end tag')
    hashes.append("'sha256-"+base64.b64encode(hashlib.sha256(code.encode()).digest()).decode()+"'")
    html=html.replace('<script defer src="'+name+'"></script>','')
    body+='<script>'+code+'</script>'
html=html.replace("default-src 'self';","default-src 'none'; script-src "+' '.join(hashes)+';').replace('</body>',body+'</body>')
Path(sys.argv[1]).write_text(html,encoding='utf8',newline='\n')
