"""Package real, already captured browser steps; never execute business actions."""
import argparse
import html
import json
from pathlib import Path
from PIL import Image

p=argparse.ArgumentParser(description=__doc__)
p.add_argument('run',type=Path)
a=p.parse_args()
steps=json.loads((a.run/'steps.json').read_text(encoding='utf-8'))
parts=['<!doctype html><html lang="vi"><meta charset="utf-8"><title>Ảnh và giải thích từng bước</title><style>body{font:18px/1.6 Georgia;max-width:1200px;margin:auto;padding:24px}img{max-width:100%}article{border-top:1px solid #aaa;padding:20px 0}</style><h1>Bằng chứng browser từng bước</h1>']
for s in steps:
    img=a.run/s['screenshot']
    with Image.open(img) as im:
        if not s.get('image_crop'):
            im.crop((0,120,im.width,im.height)).save(img)
            s['image_crop']='Removed Chrome tab/address/bookmark strip top120px; application pixels unchanged.'
    parts.append('<article><h2>'+html.escape(s['case_id']+' / '+s['step_id']+' — '+s['purpose'])+'</h2>')
    for label,key in [('Vai trò','role'),('Tài khoản','actor'),('Thao tác','action'),('Mong đợi','expected'),('Thực tế','actual'),('Trạng thái','status')]:
        parts.append('<p><b>'+label+':</b> '+html.escape(s[key])+'</p>')
    parts.append('<img src="'+html.escape(s['screenshot'])+'"></article>')
(a.run/'steps.json').write_text(json.dumps(steps,ensure_ascii=False,indent=2),encoding='utf-8')
(a.run/'screens.html').write_text(''.join(parts)+'</html>',encoding='utf-8')
print(json.dumps({'screenshots':len(steps),'html':str(a.run/'screens.html')}))
