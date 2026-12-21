import http.server, urllib.request, urllib.parse, json, re, os, html
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
os.chdir(os.path.dirname(os.path.abspath(__file__)))
class Text(HTMLParser):
 def __init__(self): super().__init__(); self.parts=[]
 def handle_data(self,d): self.parts.append(d)
def plain(s):
 p=Text(); p.feed(s); return ' '.join(' '.join(p.parts).split())
def search(q):
 url='https://www.bing.com/search?'+urllib.parse.urlencode({'q':'"'+q+'" PS4 CUSA file size version','format':'rss'})
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0'})
 with urllib.request.urlopen(req,timeout=18) as r: root=ET.fromstring(r.read(2000000))
 results=[]
 for item in root.findall('.//item')[:10]:
  title=html.unescape(item.findtext('title','')); s=plain(html.unescape(item.findtext('description',''))); t=title+' '+s
  # Only use fields found together in a search result mentioning PS4 and the game title.
  norm=lambda x: re.sub(r'[^a-z0-9]+',' ',x.lower()).strip()
  if norm(q) not in norm(t) or not re.search(r'\bPS\s*4\b',t,re.I): continue
  c=re.search(r'\bCUSA[-_ ]?\d{5}\b',t,re.I)
  z=re.search(r'\b(?:file\s*size|size)\s*[:\-]?\s*(\d+(?:[.,]\d+)?)\s*(GB|MB)\b',t,re.I)
  v=re.search(r'\b(?:version|ver\.?)\s*[:\-]?\s*(\d+(?:\.\d+){1,3})\b',t,re.I)
  if c: results.append({'cusa':re.sub(r'[-_ ]','',c.group()).upper(),'size':(z.group(1).replace(',','.')+' '+z.group(2).upper()) if z else '', 'ver':v.group(1) if v else ''})
 return results
class Handler(http.server.SimpleHTTPRequestHandler):
 def do_GET(self):
  u=urllib.parse.urlparse(self.path)
  if u.path!='/api/search': return super().do_GET()
  try:
   q=urllib.parse.parse_qs(u.query).get('q',[''])[0][:160]
   if not q: raise ValueError('missing title')
   self.reply(200,{'results':search(q)})
  except Exception: self.reply(502,{'error':'تعذر الاتصال بمصدر البحث، أعد المحاولة لاحقاً'})
 def reply(self,status,data):
  b=json.dumps(data,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(b)
if __name__=='__main__':
 print('Open http://127.0.0.1:8765 in your browser. Keep this window open.')
 http.server.ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
