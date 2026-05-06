import os, json
import asyncio
from pathlib import Path

# prepare empty data
base = Path(os.getenv('AURION_DATA_DIR', Path.cwd() / 'aurion_data')) / 'vesta'
base.mkdir(parents=True, exist_ok=True)
for fname in ['levels.json','walls.json','doors.json','windows.json','slabs.json','roofs.json']:
    p = base / fname
    if not p.exists():
        p.write_text(json.dumps({"items": []}))

from apps.vesta.engine_vesta_app import scene_ifc

async def main():
    resp = await scene_ifc()
    print('type', type(resp), 'media_type', resp.media_type)
    content = resp.body if hasattr(resp,'body') else resp.content
    print('chars', len(content))
    print(content.decode()[:500])

if __name__ == "__main__":
    asyncio.run(main())
