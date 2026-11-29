"""Prepare a separate CPU-readable copy of Hair V7 for bounded tip motion."""
import json
from pathlib import Path
import unreal as u


def main():
    path='/Game/Aura/Appearance/SM_StealthHair_V8'
    if u.EditorAssetLibrary.does_asset_exist(path):
        raise RuntimeError('Preserving existing asset: '+path)
    mesh=u.EditorAssetLibrary.duplicate_asset('/Game/Aura/Appearance/SM_StealthHair_V7',path)
    if mesh is None:
        raise RuntimeError('Prepare the V7 appearance pass first')
    mesh.set_editor_property('allow_cpu_access',True)
    if not u.EditorAssetLibrary.save_loaded_asset(mesh):
        raise RuntimeError('Could not save hair motion asset')
    root=Path(__file__).resolve().parents[1]
    report=dict(hair=path,source='/Game/Aura/Appearance/SM_StealthHair_V7',
        geometry_changed=False,allow_cpu_access=True,max_tip_offset_cm=.65,
        limits='Bounded secondary motion with pinned roots. No strand, head or environment collision solver.')
    (root/'unreal/AuraBody/Saved/Aura/stealth-hair-motion-V8.json').write_text(json.dumps(report,indent=2))
    u.log('AURA_HAIR_MOTION_ASSET: '+json.dumps(report))


if __name__=='__main__':
    main()
