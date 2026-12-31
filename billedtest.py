import json,re,urllib.request
from urllib.parse import urlsplit
R=[('asset.dr.dk',r'size%3D%28(\d+)%2C(\d+)%29',lambda m:'size%3D%28320%2C180%29'),('bmcdn.dk',r'\[width\]=\d+',lambda m:'[width]=320'),('ichef.bbci',r'/news/\d+/',lambda m:'/news/320/'),
('tmgrup',r'/thumbs/\d+x\d+/',lambda m:'/thumbs/320x180/'),('tmgrup',r'/thumbs/\d+x\d+/',lambda m:'/thumbs/480x270/'),('techcrunch',r'[?].*',lambda m:'?w=320'),('theverge',r'w=\d+$',lambda m:'w=320'),('ekstrabladet.dk/p-image',r'fs_p\d+',lambda m:'fs_p334'),
('petapixel',r'$',lambda m:'?w=320'),('fstoppers',r'large_16_9',lambda m:'medium'),('backpacker',r'$',lambda m:'?width=320'),('outsideonline',r'$',lambda m:'?width=320'),('jwplayer',r'width=\d+',lambda m:'width=320'),('turkishminute',r'$',lambda m:'?w=320'),('thetrek',r'$',lambda m:'?w=320'),('aa.com.tr',r'thumbs_b_c_',lambda m:'thumbs_b2_')]
def g(u):
    try:
        with urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'Mozilla/5.0 (iPhone)','Accept':'image/webp,image/*'}),timeout=12) as f:return f.status,f.headers.get('content-type'),len(f.read())//1024
    except Exception as e:return str(e)[:40]
im=[v['img'] for v in json.load(open('svip_data.json'))['items'].values() if v['img']]
for h,a,b in R:
    for u in list(dict.fromkeys(x for x in im if h in x and re.search(a,x)))[:3]:print(h,'| stor',g(u),'| lille',g(re.sub(a,b,u,count=1)))
