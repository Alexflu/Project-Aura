"""Local model selection; packs are revalidated before they reach the renderer."""
import json
import re
from pathlib import Path
import tempfile

from .core import AuraError
from .models import import_pack, load_pack

REFERENCE = Path(__file__).with_name('assets') / 'rig-reference' / 'model.json'
DEFAULT_MODEL = '@original'
PACK_ID = re.compile(r'[a-z][a-z0-9_.-]{2,63}-[a-f0-9]{16}')


class ModelLibrary:
    def __init__(self, profile):
        self.directory = Path(profile).with_suffix('.models')
        self.settings = Path(profile).with_suffix('.model.json')
        self.selected = DEFAULT_MODEL
        self.warning = ''
        try:
            if self.settings.exists():
                if self.settings.stat().st_size > 1024:
                    raise AuraError('Saved model selection is too large.')
                data = json.loads(self.settings.read_text(encoding='utf-8'))
                if not isinstance(data, dict) or set(data) != {'schema', 'selected'} or data['schema'] != 1:
                    raise AuraError('Invalid saved model selection.')
                self.path_for(data['selected'])
                self.selected = data['selected']
        except (OSError, ValueError, AuraError):
            self.warning = 'Saved model selection could not be read. Using Original Aura; your packs are retained.'

    def path_for(self, key):
        if key is None:
            return None
        if key == '@reference':
            return REFERENCE
        if key == '@illustrated':
            return REFERENCE.parent.parent / 'aura-illustrated-rig' / 'model.json'
        if key == '@catgirl':
            from .sprite_model import MANIFEST
            return MANIFEST
        if key == '@original':
            from .sprite_model import ORIGINAL_MANIFEST
            return ORIGINAL_MANIFEST
        if not isinstance(key, str) or not PACK_ID.fullmatch(key):
            raise AuraError('Choose a model from the local library.')
        folder = self.directory / key
        path = folder / 'model.json'
        if folder.resolve().parent != self.directory.resolve() or path.resolve().parent != folder.resolve():
            raise AuraError('Model library links must stay inside their pack.')
        return path

    def restore(self):
        try:
            path = self.path_for(self.selected)
            return self.load(self.selected, path)
        except (OSError, ValueError, AuraError):
            self.warning = 'The selected model is missing or invalid. Using Original Aura; choose another in Models.'
            if self.selected != DEFAULT_MODEL:
                try:
                    model = self.load(DEFAULT_MODEL, self.path_for(DEFAULT_MODEL))
                    self.selected = DEFAULT_MODEL
                    return model
                except (OSError, ValueError, AuraError):
                    pass
            self.warning = 'The selected model is missing or invalid. Using Classic Aura; choose another in Models.'
            self.selected = None
            return None

    def choose(self, key):
        path = self.path_for(key)
        model = self.load(key, path)
        self.settings.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=self.settings.parent,
                                             prefix='.model-', suffix='.tmp', delete=False) as output:
                temporary = Path(output.name)
                json.dump({'schema': 1, 'selected': key}, output)
            temporary.replace(self.settings)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)
        self.selected = key
        self.warning = ''
        return model

    @staticmethod
    def load(key, path):
        if key == '@catgirl':
            from .sprite_model import load_catgirl
            return load_catgirl()
        if key == '@original':
            from .sprite_model import load_original
            return load_original()
        return load_pack(path)[0] if path else None

    def import_model(self, path):
        copied, _ = import_pack(path, self.directory)
        key = copied.parent.name
        return key, self.choose(key)

    def entries(self):
        """Read bounded labels only; selecting a row validates every declared asset."""
        result = [('@original', 'Original Aura · animated 2D · default'),
                  ('@catgirl', 'Anthropomorphic Aura · 2D companion'),
                  (None, 'Classic Aura'), ('@reference', 'Reference rig'),
                  ('@illustrated', 'Aura illustrated rig · preview')]
        if not self.directory.exists():
            return result
        for folder in sorted(self.directory.iterdir()):
            if len(result) >= 133:
                break
            if not PACK_ID.fullmatch(folder.name):
                continue
            try:
                path = self.path_for(folder.name)
                if path.stat().st_size > 65536:
                    continue
                data = json.loads(path.read_text(encoding='utf-8'))
                name = data.get('name') if isinstance(data, dict) else None
                if not isinstance(name, str) or not name.isprintable() or not 1 <= len(name) <= 80:
                    continue
                result.append((folder.name, name + ' · ' + folder.name[-8:]))
            except (OSError, ValueError, AuraError):
                continue
        return result
