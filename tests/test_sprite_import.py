import json
from pathlib import Path
import tempfile
import unittest

from aura.core import AuraError
from aura.model_library import ModelLibrary
from aura.sprite_model import ORIGINAL_MANIFEST, load_sprite_pack
from tools.create_sprite_pack import create_pack


class SpriteImportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.pack = self.root / 'my-model'
        self.manifest = create_pack(ORIGINAL_MANIFEST.with_name('spritesheet.png'), self.pack,
                                   model_id='example.companion', name='Example companion', author='Example author',
                                   license_name='MIT', license_file=ORIGINAL_MANIFEST.with_name('LICENSE.txt'))

    def tearDown(self):
        self.temp.cleanup()

    def test_import_persists_selection_and_notices_without_copying_other_files(self):
        (self.pack/'unrelated.txt').write_text('not part of model')
        profile = self.root/'profile.db'
        library = ModelLibrary(profile)
        key, model = library.import_model(self.manifest)
        imported = library.path_for(key)
        self.assertEqual(model.data['id'], 'example.companion')
        self.assertTrue(ModelLibrary(profile).restore().sprite)
        self.assertEqual(set(p.name for p in imported.parent.iterdir()), {'model.json','spritesheet.png','LICENSE.txt','provenance.json'})
        self.assertIn('@original', dict(library.entries()))
        self.assertIn('@catgirl', dict(library.entries()))
        self.assertEqual(library.import_model(self.manifest)[0], key)

    def test_bad_layout_hash_and_paths_are_rejected_without_changing_selection(self):
        original = json.loads(self.manifest.read_text())
        profile = self.root/'profile.db'
        library = ModelLibrary(profile)
        library.choose('@original')
        for field, value in (('id','../escape'),('spritesheet','../elsewhere.png'),('sha256','0'*64),('cell',[128,128])):
            with self.subTest(field=field):
                self.manifest.write_text(json.dumps(dict(original, **{field:value})))
                with self.assertRaises(AuraError):
                    library.import_model(self.manifest)
                self.assertEqual(ModelLibrary(profile).selected, '@original')
        self.assertFalse(library.directory.exists())

    def test_pack_creation_preserves_existing_directory(self):
        before = self.manifest.read_bytes()
        with self.assertRaises(ValueError):
            create_pack(ORIGINAL_MANIFEST.with_name('spritesheet.png'), self.pack,
                        model_id='another', name='Other', author='Author', license_name='Private use')
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_reloading_detects_tampered_library_artwork(self):
        library = ModelLibrary(self.root/'profile.db')
        key, _ = library.import_model(self.manifest)
        library.path_for(key).with_name('spritesheet.png').write_bytes(b'bad')
        with self.assertRaises(AuraError):
            library.choose(key)
