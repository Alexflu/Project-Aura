"""Prepare reviewable release assets locally; does not publish or configure funding."""
import hashlib
import json
from pathlib import Path
import zipfile
import sys
import subprocess
import shutil
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from aura import __version__

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'artifacts'

def main():
    source=OUT/f'ProjectAura-{__version__}-source.zip'
    # Match reviewed source, including skills and launchers; exclude untracked data.
    tracked = subprocess.check_output(['git', 'ls-files', '-z'], cwd=ROOT).decode('utf-8')
    files = [ROOT / name for name in tracked.split('\0') if name and (ROOT / name).is_file()]
    with zipfile.ZipFile(source,'w',zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(files):archive.write(path,Path('ProjectAura-source')/path.relative_to(ROOT))
    release=[OUT/f'ProjectAura-{__version__}-windows-x64.zip',source,OUT/'ProjectAura-0.6-demo.mp4',
             OUT/'ProjectAura-0.6-demo.srt',OUT/'ProjectAura-0.6-demo.png',
             OUT/'aura-illustrated-motion.gif',OUT/'aura-illustrated-motion.png',
             OUT/'aura-music-reactions.gif',OUT/'aura-music-reactions.png',
             OUT/'avatar-movements.gif',OUT/'avatar-movements.png']
    for name in ('original-aura-motion.gif', 'anthropomorphic-aura-motion.gif', 'private-studio.png'):
        destination = OUT / name
        shutil.copy2(ROOT / 'docs/images' / name, destination)
        release.append(destination)
    checks={p.name:dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in release}
    (OUT/'release-manifest.json').write_text(json.dumps(dict(version=__version__,published=False,assets=checks),indent=2),encoding='utf-8')
    notes=OUT/'RELEASE-NOTES.md'
    notes.write_text((ROOT/'docs/release-0.7.md').read_text(encoding='utf-8').split('\n# 0.7.0-beta.10')[0]+'\n\n## Download contents\n\nWindows portable beta, matching contributor source ZIP, companion motion GIFs, studio screenshot and SHA-256 manifest. The older rig/music previews and entrance video are supplementary demonstrations.\n',encoding='utf-8')
    kit=OUT/f'ProjectAura-{__version__}-release-kit.zip'
    with zipfile.ZipFile(kit,'w',zipfile.ZIP_STORED) as archive:
        for path in release+[notes,OUT/'release-manifest.json']:archive.write(path,path.name)
    print(json.dumps(dict(kit=str(kit),assets=checks)))

if __name__=='__main__':main()
